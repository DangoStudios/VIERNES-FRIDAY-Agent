"""Cliente MCP (Model Context Protocol) para FRIDAY.

Permite conectar servidores MCP locales (stdio) o remotos (Streamable HTTP /
SSE) y exponer sus herramientas al agente como si fueran nativas.

El SDK oficial de MCP es asíncrono y FRIDAY es síncrono, así que cada servidor
vive en una tarea de un bucle asyncio propio, en un hilo de fondo. Esa tarea
abre el transporte, lista las herramientas y atiende las llamadas desde una
cola. Así el contexto de anyio se abre y se cierra siempre en la misma tarea
(cerrarlo desde otro hilo/tarea rompe el task group del SDK).

Configuración en config.json:

    "mcp_servers": {
      "filesystem": {
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-filesystem", "C:\\datos"],
        "env": {},
        "activo": true,
        "timeout": 60
      },
      "remoto": {
        "url": "https://ejemplo.com/mcp",
        "headers": {"Authorization": "Bearer ..."},
        "transporte": "streamable-http"
      }
    }
"""

import asyncio
import hashlib
import json
import os
import re
import shutil
import threading
from concurrent.futures import Future
from contextlib import AsyncExitStack

from core.config import cargar_config
from core.i18n import t, t_fmt

MAX_SALIDA = 12000

try:  # El resto de FRIDAY debe seguir arrancando aunque falte el SDK.
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    from mcp.client.streamable_http import streamable_http_client
    try:
        from mcp.client.sse import sse_client
    except Exception:  # pragma: no cover - según versión del SDK
        sse_client = None
    MCP_DISPONIBLE = True
    _ERROR_IMPORT = ""
except Exception as _e:  # pragma: no cover
    MCP_DISPONIBLE = False
    _ERROR_IMPORT = str(_e)


def _log(evento, **props):
    try:
        from core.logging import log_evento
        log_evento(evento, **props)
    except Exception:
        pass


def _slug(texto: str) -> str:
    limpio = re.sub(r"[^A-Za-z0-9_-]+", "_", str(texto)).strip("_")
    return limpio or "x"


def _cortar(texto: str, limite: int = MAX_SALIDA) -> str:
    texto = str(texto)
    if len(texto) <= limite:
        return texto
    mitad = limite // 2
    return texto[:mitad] + f"\n[... {len(texto) - limite} caracteres omitidos ...]\n" + texto[-mitad:]


def _resolver_comando(comando: str, args: list):
    """En Windows, npx/uvx son .cmd y CreateProcess no los ejecuta directo."""
    if os.name != "nt":
        return comando, args
    ruta = shutil.which(comando)
    objetivo = ruta or comando
    if objetivo.lower().endswith((".cmd", ".bat")):
        return "cmd", ["/c", objetivo, *args]
    return comando, args


def _esquema_openai(nombre: str, tool) -> dict:
    params = getattr(tool, "input_schema", None)
    if params is None:  # SDK 1.x
        params = getattr(tool, "inputSchema", None)
    if isinstance(params, dict):
        try:
            params = json.loads(json.dumps(params))
        except Exception:
            params = dict(params)
    else:
        params = {}
    params.pop("$schema", None)
    if params.get("type") != "object":
        params = {"type": "object", "properties": {}}
    if not isinstance(params.get("properties"), dict):
        params["properties"] = {}
    if not isinstance(params.get("required"), list):
        params.pop("required", None)
    desc = (getattr(tool, "description", None)
            or getattr(tool, "title", None)
            or t_fmt("Herramienta MCP: {}", getattr(tool, "name", "")))
    return {
        "type": "function",
        "function": {
            "name": nombre,
            "description": str(desc)[:1024],
            "parameters": params,
        },
    }


def _texto_resultado(resultado) -> str:
    partes = []
    for bloque in getattr(resultado, "content", None) or []:
        tipo = getattr(bloque, "type", "")
        if tipo == "text":
            partes.append(getattr(bloque, "text", ""))
        elif tipo == "image":
            partes.append("[imagen]")
        elif tipo == "resource":
            recurso = getattr(bloque, "resource", None)
            texto = getattr(recurso, "text", None)
            partes.append(texto if texto else f"[{getattr(recurso, 'uri', 'recurso')}]")
        else:
            partes.append(str(bloque))
    if not partes:
        estructurado = getattr(resultado, "structured_content", None)
        if estructurado:
            try:
                partes.append(json.dumps(estructurado, ensure_ascii=False))
            except Exception:
                partes.append(str(estructurado))
    texto = "\n".join(p for p in partes if p) or t("(sin salida)")
    if getattr(resultado, "is_error", False):
        texto = t("Error: ") + texto
    return _cortar(texto)


class _Conexion:
    """Estado de un servidor MCP conectado (o intentado)."""

    def __init__(self, nombre: str, cfg: dict):
        self.nombre = nombre
        self.cfg = cfg
        try:
            self.timeout = float(cfg.get("timeout") or 60)
        except (TypeError, ValueError):
            self.timeout = 60.0
        self.cola = None
        self.task_fut = None
        self.evento = threading.Event()
        self.error = ""
        self.cerrado = False
        self.tools = []
        self.mapa = {}  # nombre_openai -> tool original

    def descripcion_corta(self) -> str:
        if self.error:
            return t_fmt("ERROR · {}", self.error[:160])
        if self.cerrado:
            return t("cerrado")
        return t_fmt("OK · {} herramienta(s)", len(self.mapa))


class MCPManager:
    def __init__(self, servidores=None):
        self._servidores_arg = servidores
        self._lock = threading.RLock()
        self._loop = None
        self._hilo = None
        self._listo = False
        self._conexiones = {}
        self._errores = {}
        self._global_error = ""
        self._herramientas = {}   # nombre_openai -> (servidor, tool_name)
        self._esquemas = []

    # ------------------------------------------------------------- config
    def _config_servidores(self) -> dict:
        if self._servidores_arg is not None:
            datos = self._servidores_arg
        else:
            datos = cargar_config().get("mcp_servers") or {}
        return datos if isinstance(datos, dict) else {}

    def servidores(self) -> dict:
        return self._config_servidores()

    # ------------------------------------------------------------- lifecycle
    def iniciar(self, forzar: bool = False):
        if not MCP_DISPONIBLE:
            self._global_error = _ERROR_IMPORT
            self._listo = True
            return self
        with self._lock:
            if self._listo and not forzar:
                return self
            if forzar:
                self._cerrar()
            self._conexiones = {}
            self._errores = {}
            self._herramientas = {}
            self._esquemas = []
            self._global_error = ""

            servidores = self._config_servidores()
            activos = [(n, c) for n, c in servidores.items()
                       if isinstance(c, dict)
                       and c.get("activo", c.get("enabled", True))]
            if not activos:
                self._listo = True
                return self

            self._loop = asyncio.new_event_loop()
            self._hilo = threading.Thread(
                target=self._loop.run_forever, name="friday-mcp", daemon=True)
            self._hilo.start()

            for nombre, cfg in activos:
                try:
                    self._conectar(str(nombre), cfg)
                except Exception as e:
                    self._errores[str(nombre)] = str(e)[:300]
                    _log("mcp_connect_failed", server=str(nombre), error=str(e)[:300])
            self._listo = True
            return self

    def _conectar(self, nombre: str, cfg: dict):
        conn = _Conexion(nombre, cfg)
        conn.task_fut = asyncio.run_coroutine_threadsafe(self._lazo(conn), self._loop)
        if not conn.evento.wait(conn.timeout + 8):
            raise RuntimeError(t("tiempo de espera agotado al conectar"))
        self._conexiones[nombre] = conn
        if conn.error:
            raise RuntimeError(conn.error)

        usados = set(self._herramientas)
        for tool in conn.tools:
            original = getattr(tool, "name", "")
            if not original:
                continue
            ns = self._nombre_unico(nombre, original, usados)
            usados.add(ns)
            conn.mapa[ns] = original
            self._herramientas[ns] = (nombre, original)
            self._esquemas.append(_esquema_openai(ns, tool))

    @staticmethod
    def _nombre_unico(servidor: str, tool: str, usados: set) -> str:
        base = f"mcp__{_slug(servidor)}__{_slug(tool)}"
        if len(base) > 64:
            huella = hashlib.sha1(base.encode("utf-8")).hexdigest()[:8]
            base = base[:55] + "_" + huella
        nombre = base
        i = 2
        while nombre in usados:
            sufijo = f"_{i}"
            nombre = base[:64 - len(sufijo)] + sufijo
            i += 1
        return nombre

    async def _lazo(self, conn: _Conexion):
        """Vive mientras el servidor esté conectado; abre y cierra en la misma tarea."""
        conn.cola = asyncio.Queue()
        try:
            async with AsyncExitStack() as stack:
                read, write = await self._abrir_transporte(stack, conn)
                session = await stack.enter_async_context(
                    ClientSession(read, write, read_timeout_seconds=conn.timeout))
                await session.initialize()
                resultado = await session.list_tools()
                conn.tools = list(getattr(resultado, "tools", None) or [])
                conn.evento.set()
                while True:
                    peticion = await conn.cola.get()
                    if peticion is None:
                        break
                    tool, args, futuro = peticion
                    try:
                        respuesta = await asyncio.wait_for(
                            session.call_tool(tool, args), timeout=conn.timeout)
                        futuro.set_result(respuesta)
                    except Exception as e:
                        futuro.set_exception(e)
        except Exception as e:
            conn.error = str(e) or type(e).__name__
            conn.evento.set()
        finally:
            conn.cerrado = True

    async def _abrir_transporte(self, stack: AsyncExitStack, conn: _Conexion):
        cfg = conn.cfg
        if cfg.get("url"):
            url = str(cfg["url"])
            headers = cfg.get("headers") or {}
            if not isinstance(headers, dict):
                headers = {}
            transporte = str(cfg.get("transporte") or cfg.get("transport") or "").lower()
            if transporte == "sse":
                if sse_client is None:
                    raise RuntimeError(t("transporte SSE no disponible en este SDK"))
                return await stack.enter_async_context(
                    sse_client(url, headers=headers, timeout=conn.timeout))
            import httpx2
            cliente_http = httpx2.AsyncClient(headers=headers, timeout=conn.timeout)
            await stack.enter_async_context(cliente_http)
            return await stack.enter_async_context(
                streamable_http_client(url, http_client=cliente_http))

        comando = str(cfg.get("command") or "").strip()
        if not comando:
            raise ValueError(t("falta «command» o «url» en la configuración"))
        args = list(cfg.get("args") or [])
        comando, args = _resolver_comando(comando, args)
        entorno = dict(os.environ)
        extra = cfg.get("env") or {}
        if isinstance(extra, dict):
            entorno.update({str(k): str(v) for k, v in extra.items()})
        cwd = cfg.get("cwd")
        if cwd:
            cwd = os.path.expandvars(os.path.expanduser(str(cwd)))
        parametros = StdioServerParameters(
            command=comando, args=args, env=entorno, cwd=cwd)
        return await stack.enter_async_context(stdio_client(parametros))

    def _cerrar(self):
        if self._loop is None:
            return
        for conn in list(self._conexiones.values()):
            try:
                if conn.cola is not None:
                    self._loop.call_soon_threadsafe(conn.cola.put_nowait, None)
            except Exception:
                pass
        for conn in list(self._conexiones.values()):
            try:
                if conn.task_fut is not None:
                    conn.task_fut.result(6)
            except Exception:
                pass
        # Si alguna llamada seguía en curso, cancelar las tareas pendientes
        # deja que el SDK cierre el subproceso (stdio) antes de parar el bucle.
        pendientes = [c for c in self._conexiones.values()
                      if c.task_fut is not None and not c.task_fut.done()]
        if pendientes:
            async def _apagar():
                actual = asyncio.current_task()
                tareas = [t for t in asyncio.all_tasks() if t is not actual]
                for t in tareas:
                    t.cancel()
                await asyncio.gather(*tareas, return_exceptions=True)

            try:
                futuro = asyncio.run_coroutine_threadsafe(_apagar(), self._loop)
                futuro.result(5)
            except Exception:
                pass
        try:
            self._loop.call_soon_threadsafe(self._loop.stop)
        except Exception:
            pass
        if self._hilo is not None:
            self._hilo.join(5)
        try:
            self._loop.close()
        except Exception:
            pass
        self._loop = None
        self._hilo = None
        self._listo = False

    def detener(self):
        with self._lock:
            self._cerrar()
            self._conexiones = {}
            self._herramientas = {}
            self._esquemas = []

    def recargar(self) -> str:
        self.iniciar(forzar=True)
        return self.resumen()

    # ------------------------------------------------------------- tools
    def esquemas(self) -> list:
        self.iniciar()
        with self._lock:
            return list(self._esquemas)

    def es_herramienta(self, nombre: str) -> bool:
        self.iniciar()
        with self._lock:
            return nombre in self._herramientas

    def llamar(self, nombre: str, args: dict, timeout: float = None) -> str:
        self.iniciar()
        with self._lock:
            ref = self._herramientas.get(nombre)
        if not ref:
            return t_fmt("Error: herramienta MCP '{}' no existe.", nombre)
        servidor, tool = ref
        conn = self._conexiones.get(servidor)
        if conn is None or conn.cerrado:
            detalle = conn.error if conn is not None else t("no conectado")
            return t_fmt("Error: el servidor MCP '{}' no está disponible ({})",
                         servidor, detalle)
        futuro = Future()
        try:
            self._loop.call_soon_threadsafe(
                conn.cola.put_nowait, (tool, dict(args or {}), futuro))
        except Exception as e:
            return t_fmt("Error enviando la llamada a '{}': {}", servidor, e)
        try:
            resultado = futuro.result(timeout=timeout or conn.timeout)
        except Exception as e:
            return t_fmt("Error ejecutando '{}': {}", nombre, e)
        return _texto_resultado(resultado)

    # ------------------------------------------------------------- summary
    def resumen(self, solo_tools: bool = False, servidor: str = None) -> str:
        self.iniciar()
        if not MCP_DISPONIBLE:
            return t_fmt("SDK MCP no instalado. Instala: pip install mcp\n({})",
                         _ERROR_IMPORT)
        configurados = self._config_servidores()
        if not configurados:
            return t("No hay servidores MCP configurados.\n"
                     "Añade «mcp_servers» en config.json y usa /mcp reload.")

        if solo_tools:
            return self._resumen_tools(servidor)

        lineas = [t_fmt("🔌 MCP — {} servidor(es) · {} herramienta(s)",
                        len(configurados), len(self._herramientas))]
        for nombre, cfg in configurados.items():
            nombre = str(nombre)
            if not isinstance(cfg, dict):
                lineas.append(f"• {nombre}: {t('configuración inválida')}")
                continue
            activo = cfg.get("activo", cfg.get("enabled", True))
            if not activo:
                lineas.append(f"• {nombre}: {t('desactivado')}")
                continue
            conn = self._conexiones.get(nombre)
            if conn is None:
                error = self._errores.get(nombre, t("no conectado"))
                lineas.append(f"• {nombre}: {t('ERROR')} · {error[:160]}")
            else:
                lineas.append(f"• {nombre}: {conn.descripcion_corta()}")
        lineas.append("")
        lineas.append(t("Usa /mcp tools [servidor] para ver las herramientas."))
        return "\n".join(lineas)

    def _resumen_tools(self, servidor: str = None) -> str:
        if servidor and servidor not in self._conexiones:
            return t_fmt("Servidor MCP '{}' no encontrado o no conectado.", servidor)
        lineas = []
        for nombre, conn in self._conexiones.items():
            if servidor and nombre != servidor:
                continue
            lineas.append(t_fmt("🔧 {} — {} herramienta(s)", nombre, len(conn.mapa)))
            if conn.error:
                lineas.append(t_fmt("  ERROR: {}", conn.error[:200]))
                continue
            for ns, original in sorted(conn.mapa.items()):
                desc = ""
                for esquema in self._esquemas:
                    fn = esquema.get("function", {})
                    if fn.get("name") == ns:
                        desc = fn.get("description", "")
                        break
                lineas.append(f"  • {ns} — {desc}")
        return "\n".join(lineas) or t("(sin herramientas)")

    def nombres_tools(self) -> list:
        self.iniciar()
        with self._lock:
            return sorted(self._herramientas)


# Instancia global que usa el agente.
_gestor = None
_gestor_lock = threading.Lock()


def obtener() -> MCPManager:
    global _gestor
    with _gestor_lock:
        if _gestor is None:
            _gestor = MCPManager()
        return _gestor


def iniciar():
    return obtener().iniciar()


def detener():
    return obtener().detener()


def recargar() -> str:
    return obtener().recargar()


def resumen(solo_tools: bool = False, servidor: str = None) -> str:
    return obtener().resumen(solo_tools=solo_tools, servidor=servidor)


def esquemas() -> list:
    return obtener().esquemas()


def es_herramienta(nombre: str) -> bool:
    return obtener().es_herramienta(nombre)


def llamar(nombre: str, args: dict, timeout: float = None) -> str:
    return obtener().llamar(nombre, args, timeout=timeout)
