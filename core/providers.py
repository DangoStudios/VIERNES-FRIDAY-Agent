"""Proveedores de IA: cada persona usa SU propia key.

Integrados: DeepSeek, Gemini y FreeLLMAPI (local). Cualquier otro servicio
compatible con OpenAI se puede agregar a config.json en "proveedores".
"""
import json
import urllib.error
import time
import urllib.request
from urllib.parse import urlparse

from openai import OpenAI

from core import claves
from core.config import CFG, guardar_config
from core.i18n import t, t_fmt

HOSTS_LOCALES = {"127.0.0.1", "localhost", "::1"}

# tools_default: si se asume que soporta tool-calling hasta que se pruebe.
_PRESETS_BASE = {
    "coarena": {
        "nombre": "Coarena",
        "base_url": "https://coarena.ai/api/v1",
        "modelo": "deepseek-v4-1-flash-1017",
        "local": False, "tools_default": True,
        "ayuda_key": "Servicio compatible con OpenAI: pega tu key de Coarena",
    },
    "deepseek": {
        "nombre": "DeepSeek",
        "base_url": "https://api.deepseek.com",
        "modelo": "deepseek-flash",
        "local": False, "tools_default": True,
        "ayuda_key": "Key en platform.deepseek.com",
    },
    "gemini": {
        "nombre": "Gemini",
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "modelo": "gemini-flash-latest",
        "local": False, "tools_default": True,
        "ayuda_key": "Key gratis en aistudio.google.com/apikey",
    },
    "freellm": {
        "nombre": "FreeLLMAPI",
        "base_url": "http://127.0.0.1:31415/v1",
        "modelo": "auto",
        "local": True, "tools_default": False, "key_opcional": True,
        "ayuda_key": "Servidor local: debe estar abierto en tu PC. La key es opcional.",
    },
}
ORDEN_BASE = ["coarena", "deepseek", "gemini", "freellm"]
# Quién responde primero a charla simple (barato/gratis primero)
PRIORIDAD_SIMPLE = ["freellm", "gemini", "coarena", "deepseek"]


def _presets() -> dict:
    """Devuelve PRESETS con textos de ayuda traducidos al idioma actual."""
    return {
        pid: {**preset, "ayuda": t(preset["ayuda_key"])}
        for pid, preset in _PRESETS_BASE.items()
    }


def PRESETS():
    """Compatibilidad: devuelve PRESETS con ayuda traducida."""
    return _presets()


class ErrorProveedor(Exception):
    pass


# ----------------------------------------------------------- seguridad URL

def validar_url(url: str) -> str:
    """Una key solo viaja por HTTPS (o por HTTP hacia esta misma PC)."""
    url = (url or "").strip()
    p = urlparse(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise ErrorProveedor(t("La URL debe empezar con https://"))
    if p.username or p.password:
        raise ErrorProveedor(t("La URL no puede llevar usuario ni contraseña."))
    if p.scheme == "http" and p.hostname not in HOSTS_LOCALES:
        raise ErrorProveedor(
            t("Por seguridad, solo se permite http:// hacia 127.0.0.1/localhost. "
              "Usa https:// para servicios en internet."))
    return url


# ---------------------------------------------------------- ajustes guardados

def _ajustes() -> dict:
    return CFG.setdefault("proveedores", {})


def _def(prov_id: str) -> dict:
    """Preset + lo que el usuario cambió (sin la key)."""
    base = dict(PRESETS().get(prov_id, {
        "nombre": prov_id, "base_url": "", "modelo": "",
        "local": False, "tools_default": True, "ayuda": "",
    }))
    base.update({k: v for k, v in _ajustes().get(prov_id, {}).items()
                 if k in ("nombre", "base_url", "modelo", "activo", "tools")})
    base["id"] = prov_id
    return base


def ids() -> list[str]:
    extra = [i for i in _ajustes() if i not in ORDEN_BASE]
    return ORDEN_BASE + extra


def listar() -> list[dict]:
    salida = []
    for i in ids():
        d = _def(i)
        d["tiene_clave"] = claves.hay(i)
        d["activo"] = bool(d.get("activo", False))
        salida.append(d)
    return salida


def _usable(d: dict) -> bool:
    if not d["activo"]:
        return False
    return d.get("local") or d["tiene_clave"]


def guardar_proveedor(prov_id: str, *, base_url=None, modelo=None,
                      activo=None, clave=None) -> bool:
    """Devuelve True si la key quedó guardada de forma persistente."""
    persistente = True
    aj = _ajustes().setdefault(prov_id, {})
    if base_url is not None:
        aj["base_url"] = validar_url(base_url)
    if modelo is not None:
        aj["modelo"] = modelo.strip()
    if activo is not None:
        aj["activo"] = bool(activo)
    if clave is not None and clave.strip():
        persistente = claves.guardar(prov_id, clave)
        aj["tools"] = None          # key nueva: volver a probar capacidades
    guardar_config(CFG)
    _cache.clear()
    return persistente


def quitar_clave(prov_id: str) -> None:
    claves.borrar(prov_id)
    _ajustes().setdefault(prov_id, {})["activo"] = False
    guardar_config(CFG)
    _cache.clear()


# ----------------------------------------------------------------- clientes

# openai 3.5x usa httpx; versiones posteriores empaquetan httpx2. Importar el
# que exista evita que la app empaquetada falle con ModuleNotFoundError.
try:
    import httpx
except ImportError:  # pragma: no cover - depende de la versión instalada
    import httpx2 as httpx

_cache: dict[str, tuple] = {}


def _participante(d: dict):
    if d["id"] in _cache:
        return _cache[d["id"]]
    url = validar_url(d["base_url"])
    # FreeLLMAPI encadena varios proveedores gratuitos y puede tardar más de
    # un minuto; darle solo 60 s provoca cortes ("client disconnected") justo
    # cuando ya iba a responder.
    if d.get("local"):
        timeout = httpx.Timeout(180.0, connect=10.0)
    else:
        timeout = httpx.Timeout(90.0, connect=15.0)
    cliente = OpenAI(base_url=url, api_key=claves.obtener(d["id"]) or "sin-clave",
                     timeout=timeout, max_retries=1)
    _cache[d["id"]] = (d["nombre"], cliente, d["modelo"])
    return _cache[d["id"]]


def _soporta_tools(d: dict) -> bool:
    t = d.get("tools")
    return d.get("tools_default", True) if t is None else bool(t)


def activos() -> list[dict]:
    return [d for d in listar() if _usable(d)]


def participantes() -> list[tuple]:
    """Todos los configurados y activos: (nombre, cliente, modelo)."""
    return [_participante(d) for d in activos()]


def ejecutores() -> list[tuple]:
    """Los que pueden usar herramientas (PowerShell, archivos...)."""
    return [_participante(d) for d in activos() if _soporta_tools(d)]


def para_chat_simple() -> list[tuple]:
    por_id = {d["id"]: d for d in activos()}
    orden = [i for i in PRIORIDAD_SIMPLE if i in por_id] + \
            [i for i in por_id if i not in PRIORIDAD_SIMPLE]
    return [_participante(por_id[i]) for i in orden]


def por_nombre(nombre: str):
    for d in activos():
        if d["nombre"] == nombre:
            return _participante(d)
    return None


def nombres_activos() -> list[str]:
    return [d["nombre"] for d in activos()]


# ------------------------------------------------------------------ pruebas

def servidor_local_activo(prov_id: str, espera: float = 1.5) -> bool:
    """¿Hay algo escuchando en la URL local? (FreeLLMAPI debe estar abierto)."""
    d = _def(prov_id)
    try:
        url = validar_url(d["base_url"]).rstrip("/") + "/models"
        with urllib.request.urlopen(url, timeout=espera):
            return True
    except urllib.error.HTTPError:
        return True        # respondió (aunque sea 401/404): el servidor existe
    except Exception:
        return False


_TOOL_PING = [{
    "type": "function",
    "function": {
        "name": "ping",
        "description": "Devuelve pong. Úsala siempre que se te pida hacer ping.",
        "parameters": {"type": "object", "properties": {}},
    },
}]


def probar(prov_id: str) -> dict:
    """Prueba real: chat + tool-calling. Guarda si soporta herramientas."""
    d = _def(prov_id)
    clave = claves.obtener(prov_id)
    if not d.get("local") and not clave:
        return {"ok": False, "detalle": t("Falta la API key."), "tools": None, "ms": 0}
    try:
        validar_url(d["base_url"])
    except ErrorProveedor as e:
        return {"ok": False, "detalle": str(e), "tools": None, "ms": 0}
    if d.get("local") and not servidor_local_activo(prov_id):
        return {"ok": False, "tools": None, "ms": 0, "detalle":
                t_fmt("No hay nada escuchando en {}. Abre {} en tu PC y vuelve a probar.",
                      d['base_url'], d['nombre'])}

    _cache.pop(prov_id, None)
    nombre, cliente, modelo = _participante(d)
    t0 = time.time()
    try:
        cliente.chat.completions.create(
            model=modelo, max_tokens=64,
            messages=[{"role": "user", "content": "Responde solo: OK"}])
        ms = int((time.time() - t0) * 1000)
    except Exception as e:
        return {"ok": False, "tools": None, "ms": 0,
                "detalle": _explicar(e, clave, d)}

    # None = aún no se ha comprobado. Se conserva salvo que haya una prueba
    # concluyente: antes cualquier tropiezo (timeout, respuesta sin tool_call)
    # marcaba el modelo como "no usa herramientas" y FreeLLMAPI quedaba
    # degradado a chat para siempre.
    tools = d.get("tools")
    try:
        r = cliente.chat.completions.create(
            model=modelo, max_tokens=120, tools=_TOOL_PING, tool_choice="auto",
            messages=[{"role": "user", "content":
                       "Usa la herramienta ping y responde solo con su resultado."}])
        if r.choices[0].message.tool_calls:
            tools = True
        # Si respondió con texto no se puede concluir que NO soporte tools:
        # se mantiene el valor anterior y se comprobará al usarlo de verdad.
    except Exception as e:
        if clasificar_error_tools(e):
            tools = False

    if tools is not None:
        _ajustes().setdefault(prov_id, {})["tools"] = tools
        guardar_config(CFG)
        _cache.clear()
    detalle = t_fmt("Conectado ({} ms).", ms)
    if tools is False:
        detalle += t(" Este modelo no usa herramientas: solo servirá para chat.")
    elif tools is None:
        detalle += t(" No pude comprobar si usa herramientas (tardó demasiado).")
    return {"ok": True, "detalle": detalle, "tools": tools, "ms": ms}


def clasificar_error_tools(e: Exception) -> str:
    """Clasifica fallos relacionados con el uso de herramientas.

    Devuelve:
      "inline"      -> el modelo escribió el tool-call como texto (Nemotron/Kilo).
                       Reintentar sin herramientas funciona.
      "unsupported" -> el proveedor/modelo rechaza tools o su esquema.
      ""            -> el error no tiene que ver con herramientas.
    """
    texto = str(e).lower()
    if ("unparseable inline tool-call" in texto
            or "inline tool-call" in texto
            or "<tool_call>" in texto
            or "<function" in texto
            or ("empty completion" in texto and "no tool calls" in texto)):
        return "inline"
    if ("no endpoints found that support tool use" in texto
            or "does not support tool" in texto
            or "tools are not supported" in texto
            or "tool use is not supported" in texto
            or "function calling is not supported" in texto
            or "invalid schema for function" in texto
            or "tool_choice" in texto
            or ("tools" in texto and "unsupported" in texto)
            or ("tools" in texto and "invalid" in texto)):
        return "unsupported"
    return ""


def mensaje_error(e: Exception) -> str:
    """Traduce errores técnicos del proveedor a un texto claro para el usuario."""
    import openai

    texto = str(e)
    tipo_tools = clasificar_error_tools(e)
    if tipo_tools == "inline":
        return t("El modelo devolvió las herramientas como texto en vez de usarlas. "
                 "Reintento sin herramientas; para acciones en el PC activa DeepSeek o Gemini.")
    if tipo_tools == "unsupported":
        return t("Este modelo no admite herramientas. Se usará solo para chat; "
                 "para actuar en el PC activa DeepSeek o Gemini en «⚙ Ajustes».")

    bajo = texto.lower()
    if isinstance(e, openai.APITimeoutError) or "timed out" in bajo or "timeout" in bajo:
        return t("El servicio tardó demasiado en responder. Prueba otra vez o elige otro proveedor.")
    if isinstance(e, openai.APIConnectionError) or "connection" in bajo:
        return t("No se pudo conectar con el proveedor. Revisa tu internet o que FreeLLMAPI siga abierto.")
    if isinstance(e, openai.AuthenticationError) or "401" in bajo or "invalid api key" in bajo:
        return t("La API key no es válida o fue revocada.")
    if isinstance(e, openai.RateLimitError) or "429" in bajo or "too many requests" in bajo:
        return t("Límite de uso o saldo agotado en este servicio. Espera un momento o cambia de proveedor.")
    if "empty completion" in bajo or "(sin respuesta)" in bajo:
        return t("El modelo no devolvió ninguna respuesta. Prueba otra vez con otra pregunta.")
    if isinstance(e, openai.NotFoundError) or "404" in bajo:
        return t("El modelo configurado no existe o el proveedor no está disponible. Revisa «⚙ Ajustes».")
    if "500" in bajo or "502" in bajo or "503" in bajo or "internal server" in bajo:
        return t("El proveedor tuvo un fallo interno. Inténtalo de nuevo en unos segundos.")
    # Nunca mostrar cuerpos JSON enormes ni posibles claves en la interfaz.
    return claves.enmascarar(texto[:300], *[claves.obtener(i) for i in ids()])


def id_por_nombre(nombre: str):
    """Id interno de un proveedor a partir del nombre visible."""
    for d in listar():
        if d["nombre"] == nombre:
            return d["id"]
    return None


def marcar_tools(prov_id: str, valor) -> None:
    """Guarda si el proveedor puede usar herramientas (None = sin comprobar)."""
    if not prov_id:
        return
    _ajustes().setdefault(prov_id, {})["tools"] = valor
    guardar_config(CFG)
    _cache.clear()


def _explicar(e: Exception, clave: str, d: dict) -> str:
    import openai
    if clasificar_error_tools(e):
        txt = mensaje_error(e)
    elif isinstance(e, openai.AuthenticationError):
        txt = t("La API key no es válida o fue revocada.")
    elif isinstance(e, openai.NotFoundError):
        txt = t_fmt("El modelo «{}» no existe en este servicio. Revisa el nombre.", d['modelo'])
    elif isinstance(e, openai.RateLimitError):
        txt = t("Límite de uso o saldo agotado en este servicio.")
    elif isinstance(e, openai.APITimeoutError):
        txt = t("El servicio tardó demasiado en responder.")
    elif isinstance(e, openai.APIConnectionError):
        txt = t("No se pudo conectar. Revisa tu internet o la URL.")
    else:
        txt = str(e)[:160]
    return claves.enmascarar(txt, clave)


# -------------------------------------------------- migración desde v0 (keys
# en texto plano dentro de config.json) -> almacén seguro

def migrar_config_antigua() -> list[str]:
    movidos = []
    for viejo in ("coarena", "apinex", "freellm"):
        bloque = CFG.get(viejo)
        if not isinstance(bloque, dict):
            continue
        clave = (bloque.get("api_key") or "").strip()
        url = bloque.get("base_url", "")
        try:
            validar_url(url)
        except ErrorProveedor:
            CFG.pop(viejo, None)
            continue
        aj = _ajustes().setdefault(viejo, {})
        aj.setdefault("nombre", {"coarena": "Coarena", "apinex": "APInex",
                                 "freellm": "FreeLLMAPI"}[viejo])
        aj["base_url"] = url
        aj["modelo"] = bloque.get("model", "")
        aj["activo"] = True
        if clave and clave not in ("local", "sin-clave"):
            claves.guardar(viejo, clave)
        elif viejo == "freellm" and clave:
            claves.guardar(viejo, clave)
        CFG.pop(viejo, None)             # fuera la key en texto plano
        movidos.append(viejo)
    if movidos:
        guardar_config(CFG)
    return movidos


def id_publico(nombre: str) -> str:
    """Para telemetría: solo ids integrados; cualquier otro nombre -> 'otro'."""
    for d in listar():
        if d["nombre"] == nombre:
            # PRESETS es una función (devuelve los presets traducidos); para
            # comprobar si el id es de un proveedor integrado usamos la base.
            return d["id"] if d["id"] in _PRESETS_BASE else "otro"
    return "otro"


def obtener_estado_proveedor(prov_id: str) -> dict:
    """
    Devuelve un diccionario con el estado amigable del proveedor.
    Usado en la UI para mostrar mensajes claros al usuario.
    """
    d = _def(prov_id)
    es_local = d.get("local", False)
    nombre = d["nombre"]
    base_url = d["base_url"]

    if not es_local:
        # Proveedores en internet: verificar si tiene clave activa
        tiene_clave = claves.hay(prov_id)
        if not tiene_clave:
            return {
                "activo": False,
                "mensaje": t_fmt("{}: No tiene API key configurada.", nombre),
                "consejo": t_fmt("Pega tu API key en ⚙ Proveedores → {}.", nombre),
                "tipo": "missing_key"
            }
        # Tiene clave, asume activo (puede fallar después al probar)
        return {
            "activo": True,
            "mensaje": t_fmt("{}: Configurado (modo en internet).", nombre),
            "consejo": None,
            "tipo": "configured"
        }
    else:
        # Proveedor local (FreeLLMAPI)
        if servidor_local_activo(prov_id):
            return {
                "activo": True,
                "mensaje": t_fmt("{}: Servidor detectado en {}.", nombre, base_url),
                "consejo": t("El servidor está activo y listo para usar."),
                "tipo": "local_activo"
            }
        else:
            return {
                "activo": False,
                "mensaje": t_fmt("{}: No hay nada en {}.", nombre, base_url),
                "consejo": t("Abre FreeLLMAPI en tu PC y asegúrate de que está corriendo."),
                "tipo": "local_inactivo"
            }
