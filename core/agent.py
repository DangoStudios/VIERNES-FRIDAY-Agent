import json
import os
import re
import time
import platform
import threading
import unicodedata
from datetime import datetime

from core import handoff, mcp, providers, telemetry
from core.config import CFG
from core.memory import leer_memoria
from core.skills import cargar_skills, listar_skills, texto_skills_para_system, usar_skill
from core.tools import (
    TOOLS, FUNCIONES, SEGURAS, RE_PELIGROSO, WORKDIR, CLAVE_RESUMEN,
    _ruta, _cortar, _es_binario,
)
from core.i18n import t, t_fmt, es_ingles

MAX_PASOS_AGENTE = 40
MAX_HISTORIAL = 20
DEBATE_RONDAS_CRITICA = 1
ACCIONES_VAN_AL_DEBATE = False

# Tool-calls escritos como texto (Nemotron, Kilo y otros modelos gratuitos).
# Detectarlos permite reintentar en modo chat en vez de enseñar etiquetas raras.
_RE_TOOL_TEXTO = re.compile(r"(?is)<\s*(tool_call|function)\b|\[\s*tool_call\s*\]|<\|\s*tool")

SKILLS = cargar_skills()

# Palabras clave para clasificación - se evalúan dinámicamente según el idioma actual
def _palabras_complejas():
    if es_ingles():
        return (
            "code", "script", "program", "function", "bug", "python", "html", "javascript",
            "analyze", "plan", "strategy", "write", "optimize", "refactor", "fix",
            "correct", "design", "compare", "step by step", "essay", "article",
        )
    return (
        "codigo", "script", "guion", "programa", "funcion", "bug", "python", "html", "javascript",
        "analiza", "planifica", "estrategia", "redacta", "optimiza", "refactoriza", "arregla",
        "corrige", "disena", "compara", "paso a paso", "ensayo", "articulo",
    )


def _palabras_accion():
    if es_ingles():
        return (
            "clean", "clear", "empty", "delete", "remove", "open", "close", "move",
            "copy", "paste", "clipboard", "notify", "execute", "run", "install",
            "list", "folder", "file", "search", "find", "download", "create", "save",
            "disk", "cpu", "ram", "pc", "read", "write", "web", "research",
            "verify", "update", "show me", "short", "shorts",
        )
    return (
        "limpia", "limpiar", "vacia", "vaciar", "elimina", "eliminar", "borra", "borrar", "abre",
        "abrir", "cierra", "cerrar", "mueve", "mover", "copia", "copiar", "pega", "pegar",
        "portapapeles", "notifica", "ejecuta", "ejecutar", "instala", "instalar", "lista", "listar",
        "carpeta", "archivo", "busca", "buscar", "descarga", "descargar", "crea", "crear", "guarda",
        "guardar", "disco", "cpu", "ram", "pc", "lee", "leer", "escribe", "web", "investiga",
        "verifica", "actualiza", "muestrame", "short", "shorts",
    )


def _re_compleja():
    return re.compile(r"\b(?:" + "|".join(_palabras_complejas()) + r")", re.I)


def _re_accion():
    return re.compile(r"\b(?:" + "|".join(_palabras_accion()) + r")\b", re.I)


def _system_prompt():
    return t("""Eres VIERNES, un agente autónomo de escritorio en Windows 11.
Investigas, actúas y verificas. No inventes resultados de herramientas.

1. Entiende el objetivo. Si puedes avanzar con una suposición razonable, avanza.
2. Explora antes de actuar (list_dir, read_file, glob, grep, powershell).
3. Tareas largas: usa todo_write y actualiza estados.
4. Verifica después de actuar.
5. Responde en el idioma del usuario, directo. Usa markdown ligero.

HERRAMIENTAS: usa SIEMPRE el mecanismo nativo de tool_calls de la API. Nunca
escribas etiquetas <function>, <tool_call> ni similares dentro del texto: si no
puedes llamar a una herramienta, dilo con palabras en vez de simular la llamada.

Si aplica una skill, sigue sus instrucciones.

MEMORIA: con `recordar` guarda datos estables del usuario (su nombre, preferencias,
proyectos) cuando los mencione. Nunca guardes contraseñas ni API keys.

RELEVO ENTRE AGENTES
Si el system prompt incluye un bloque "RELEVO DE OTRO AGENTE", significa que otro
agente (u otro modelo) se quedó a medias y te dejó el estado en disco. Antes de tocar
nada: comprueba tú mismo las rutas con list_dir/read_file/powershell. No te fíes
del texto del relevo, fíate del disco. Continúa desde "siguiente", no repitas lo
que está en "no repetir", y si hay "PREGUNTA AL USUARIO" pregúntale antes de
actuar. Cuando termines ese trabajo, dilo claramente en tu respuesta.
Si tú te quedas bloqueado o sin pasos, usa handoff_emitir para dejar el relevo.""")


class Detenido(Exception):
    pass


class Relevo(Exception):
    """El agente en curso no puede continuar y hay que pasar el testigo.

    No es un error fatal: el estado ya quedó en disco (handoff) y el siguiente
    participante de la cadena lo recibe inyectado en su system prompt.
    """

    def __init__(self, de, reason, state="", siguiente=None):
        self.de = de
        self.reason = reason
        self.state = state
        self.siguiente = siguiente or []
        super().__init__(t_fmt("{} no puede continuar ({})", de, reason))


def _norm(texto: str) -> str:
    s = unicodedata.normalize("NFD", texto.lower())
    return "".join(ch for ch in s if unicodedata.category(ch) != "Mn")


class MotorAgente:
    """Cerebro del agente; la UI le pasa callbacks de estado/permisos."""

    def __init__(self, ui):
        self.ui = ui
        self.historial = []
        self.fallos = {}
        self._agotado = {}
        self.permitidos = set()
        self.auto_aprobar = False
        self._tools_ejecutadas = 0
        self.detener_ev = threading.Event()
        # Proveedores que fallaron al usar herramientas en esta sesión: se
        # degradan a chat para no repetir el mismo error en cada mensaje.
        self._sin_tools = set()
        # --- estado para el relevo a otro agente ---
        self.tarea_actual = ""
        self.acciones = []          # [{step, action, evidence}]
        self.ultimo_error = ""
        self._relevo_reclamado = False

    # ------------------------------------------------------- callbacks UI

    def _estado(self, texto: str):
        """Callback para mensajes de estado (espera, pensando, etc.)."""
        if hasattr(self.ui, "estado"):
            self.ui.estado(texto)

    def _aviso(self, texto: str):
        """Callback para avisos/notificaciones."""
        if hasattr(self.ui, "escribir_aviso"):
            self.ui.escribir_aviso(texto)

    def _debate(self, titulo: str, texto: str):
        """Callback para debate."""
        if hasattr(self.ui, "escribir_debate"):
            self.ui.escribir_debate(titulo, texto)

    # ------------------------------------------------------- proveedores

    @staticmethod
    def _sin_proveedores():
        return RuntimeError(
            t("Todavía no configuraste ninguna IA. Abre «⚙ Proveedores», pega tu "
              "API key de DeepSeek o Gemini (o abre FreeLLMAPI) y pulsa Probar."))

    @staticmethod
    def _sin_ejecutores():
        return RuntimeError(
            t("Las IAs activas solo sirven para chat (no usan herramientas). "
              "Para actuar en tu PC activa DeepSeek o Gemini en «⚙ Proveedores»."))

    def _marcar_agotado(self, nombre, exc) -> bool:
        """Si el error es de cuota/límite, deja ese proveedor en pausa 10 minutos."""
        texto = str(exc).lower()
        estado = getattr(exc, "status_code", None)
        claves = ("quota", "insufficient", "balance", "credit", "rate limit",
                  "limit exceeded", "exhaust", "too many requests")
        if estado in (402, 429) or any(k in texto for k in claves):
            self._agotado[nombre] = time.time() + 600
            return True
        return False

    def _ordenar(self, orden):
        """Los que están en pausa por cuota pasan al final (no se descartan)."""
        ahora = time.time()
        libres = [p for p in orden if self._agotado.get(p[0], 0) <= ahora]
        return libres + [p for p in orden if p not in libres]

    def cargar_historial(self, mensajes):
        """Retoma un chat guardado: la IA que responda sigue con ese contexto."""
        self.historial = [dict(m) for m in mensajes][-MAX_HISTORIAL:]

    def _orden_accion(self):
        orden = [p for p in providers.ejecutores() if p[0] not in self._sin_tools]
        if orden:
            return self._ordenar(orden)
        if providers.participantes():
            raise self._sin_ejecutores()
        raise self._sin_proveedores()

    def _ejecutores_disponibles(self):
        """Proveedores que pueden usar herramientas (sin los degradados a chat)."""
        return [p for p in providers.ejecutores() if p[0] not in self._sin_tools]

    def _mensajes_sin_tools(self, mensajes, nombre):
        """Copia del contexto avisando de que este proveedor no usará tools."""
        copia = [dict(m) for m in mensajes]
        aviso = t(
            "IMPORTANTE: en este turno NO tienes herramientas disponibles. No escribas "
            "tool_calls ni etiquetas <function>. Si la tarea requiere tocar el PC, "
            "explica brevemente que el proveedor actual no puede y que active DeepSeek "
            "o Gemini en «⚙ Ajustes».")
        if copia and copia[0].get("role") == "system":
            copia[0]["content"] = str(copia[0].get("content", "")) + "\n\n" + aviso
        else:
            copia.insert(0, {"role": "system", "content": aviso})
        self._sin_tools.add(nombre)
        return copia

    def _limpiar_tool_calls_en_texto(self, texto: str) -> str:
        """Quita tool-calls escritos como texto (algunos modelos gratuitos lo hacen)."""
        if not texto:
            return texto
        limpio = re.sub(r"(?is)<tool_call>.*?(?:</tool_call>|$)", "", texto)
        limpio = re.sub(r"(?is)<function[^>]*>.*?(?:</function>|$)", "", limpio)
        limpio = re.sub(r"(?is)<\s*/?\s*function[^>]*>", "", limpio)
        limpio = re.sub(r"(?is)<\s*/?\s*tool_call[^>]*>", "", limpio)
        return limpio.strip()

    def reset_chat(self):
        self.historial = []
        self.permitidos.clear()
        # En un chat nuevo se reintenta usar herramientas (el fallo pudo ser
        # puntual); si vuelve a fallar, se degrada otra vez sin molestar.
        self._sin_tools.clear()

    def stop(self):
        self.detener_ev.set()

    def clear_stop(self):
        self.detener_ev.clear()

    def _chk(self):
        if self.detener_ev.is_set():
            raise Detenido()

    def mensajes_base(self, contenido, extra_system=""):
        entorno = (
            f"\n{t('ENTORNO')}\n- {t('Carpeta de trabajo')}: {WORKDIR}\n"
            f"- {t('Usuario')}: {platform.node()} · {platform.platform()}\n"
            f"- {t('Fecha')}: {datetime.now().strftime('%d/%m/%Y %H:%M')}"
        )
        sistema = _system_prompt() + entorno + f"\n\n{leer_memoria()}\n\n{texto_skills_para_system(SKILLS)}"
        relevo = handoff.contexto_para_prompt()
        if relevo:
            sistema += "\n\n" + relevo
        if extra_system:
            sistema += f"\n\n{extra_system}"
        return [{"role": "system", "content": sistema}] + list(self.historial) + [
            {"role": "user", "content": contenido}
        ]

    def guardar_historial(self, texto_usuario, respuesta):
        self.historial.append({"role": "user", "content": texto_usuario})
        self.historial.append({"role": "assistant", "content": respuesta})
        if len(self.historial) > MAX_HISTORIAL:
            self.historial = self.historial[-MAX_HISTORIAL:]

    def llamar_texto(self, participante, mensajes, temperature=0.4):
        nombre, cliente, modelo = participante
        try:
            resp = cliente.chat.completions.create(
                model=modelo, messages=mensajes, temperature=temperature
            )
            texto = (resp.choices[0].message.content or "").strip()
            if not texto:
                self.fallos[nombre] = t("respuesta vacía")
                return None
            return texto
        except Exception as e:
            self.fallos[nombre] = providers.mensaje_error(e)
            self._marcar_agotado(nombre, e)
            return None

    def _crear(self, cliente, **kw):
        try:
            return cliente.chat.completions.create(**kw)
        except Exception as e:
            # Si el modelo ha rechazado las herramientas, reintentar idéntico
            # solo hace esperar al usuario: que lo maneje el respaldo.
            if providers.clasificar_error_tools(e):
                raise
            time.sleep(2)
            self._chk()
            return cliente.chat.completions.create(**kw)

    def ejecutar_herramienta(self, nombre_fn, args):
        self._chk()
        self.ui.ui_llamada(nombre_fn, args)

        if nombre_fn == "todo_write":
            tareas = args.get("tareas", [])
            limpias = []
            for tarea in tareas if isinstance(tareas, list) else []:
                if isinstance(tarea, str):
                    limpias.append({"tarea": tarea, "estado": "pendiente"})
                elif isinstance(tarea, dict):
                    limpias.append({
                        "tarea": str(tarea.get("tarea", "")),
                        "estado": tarea.get("estado", "pendiente"),
                    })
            self.ui.actualizar_plan(limpias)
            resultado = t_fmt("Plan actualizado ({} tareas).", len(limpias))
        elif nombre_fn == "listar_skills":
            resultado = listar_skills(SKILLS)
        elif nombre_fn == "usar_skill":
            resultado = usar_skill(
                SKILLS, args.get("nombre_skill", ""), args.get("parametro", "")
            )
        elif mcp.es_herramienta(nombre_fn):
            # Herramienta expuesta por un servidor MCP (mcp__servidor__tool).
            if not self.ui.autorizar(nombre_fn, args):
                self._chk()
                resultado = t("El usuario denegó la acción.")
            else:
                self._chk()
                self.ui.estado(t_fmt("Ejecutando {}...", nombre_fn))
                resultado = mcp.llamar(nombre_fn, args)
                self._tools_ejecutadas += 1
                telemetry.evento("herramienta", herramienta=nombre_fn)
                self._anotar_accion(nombre_fn, args, resultado)
                self._reclamar_relevos()
        elif nombre_fn not in FUNCIONES:
            resultado = t_fmt("Error: herramienta '{}' no existe.", nombre_fn)
        elif not self.ui.autorizar(nombre_fn, args):
            self._chk()
            resultado = t("El usuario denegó la acción.")
        else:
            self._chk()
            self.ui.estado(t_fmt("Ejecutando {}...", nombre_fn))
            try:
                resultado = FUNCIONES[nombre_fn](**args)
            except Exception as e:
                resultado = t_fmt("Error al ejecutar {}: {}", nombre_fn, e)
                self.ultimo_error = resultado
            self._tools_ejecutadas += 1
            telemetry.evento("herramienta", herramienta=nombre_fn)
            self._anotar_accion(nombre_fn, args, resultado)
            self._reclamar_relevos()

        resultado = _cortar(str(resultado))
        self.ui.ui_resultado(resultado)
        return resultado

    # ------------------------------------------------------------- relevo

    def _anotar_accion(self, nombre_fn, args, resultado):
        """Guarda evidencia verificable de cada acción, para el handoff."""
        texto = str(resultado)
        fallo = texto.startswith((t("Error"), t("[código de salida"), t("El usuario denegó")))
        clave = CLAVE_RESUMEN.get(nombre_fn)
        detalle = str(args.get(clave, "")) if clave else ""
        if nombre_fn == "powershell":
            detalle = str(args.get("comando", ""))[:200]
        elif nombre_fn.startswith("mcp__"):
            detalle = ", ".join(f"{k}={v}" for k, v in list(args.items())[:2])[:200]
        entrada = {
            "step": len(self.acciones) + 1,
            "action": f"{nombre_fn} {detalle}".strip()[:200],
        }
        if fallo:
            entrada["error"] = texto[:200]
            self.ultimo_error = texto[:200]
        else:
            entrada["evidence"] = texto.split("\n")[0][:200]
        self.acciones.append(entrada)
        if len(self.acciones) > 40:
            self.acciones = self.acciones[-40:]

    def _reclamar_relevos(self):
        """Marca como tomados los relevos pendientes (una vez por turno).

        Se llama cuando el agente ya ha empezado a actuar de verdad: a partir de
        ahí el testigo es suyo y el handoff no debe reinyectarse en cada turno.
        """
        if self._relevo_reclamado:
            return
        self._relevo_reclamado = True
        for ruta, _ in handoff.pendientes():
            msg = handoff.reclamar(ruta)
            self.ui.escribir_aviso(t_fmt("Relevo tomado: {}", os.path.basename(ruta)))

    def emitir_relevo(self, reason, state, siguiente=None, ask=None, avoid=None,
                      de="viernes", para="coarena"):
        """Deja constancia en disco de dónde se quedó, para que otro agente siga."""
        hechos = [a for a in self.acciones if "evidence" in a]
        fallos = [a for a in self.acciones if "error" in a]
        ultima = ""
        for a in reversed(self.acciones):
            m = handoff.RE_RUTA.search(str(a.get("evidence", "")))
            if m:
                ultima = m.group(0)
                break
        try:
            ruta = handoff.emitir(
                task=self.tarea_actual or t("(tarea sin título)"),
                reason=reason,
                state=state,
                last_verified=ultima,
                done=hechos[-8:],
                failed=fallos[-8:],
                avoid=avoid or [f["action"] for f in fallos[-3:]],
                siguiente=siguiente or [],
                ask=ask or [],
                context=t_fmt("{} acciones ejecutadas", len(self.acciones)),
                de=de,
                para=para,
            )
            self.ui.escribir_aviso(t_fmt("Relevo guardado -> {}", ruta))
            return ruta
        except Exception as e:
            self.ui.escribir_aviso(t_fmt("No se pudo guardar el relevo: {}", e))
            return None

    def agente(self, participante, mensajes):
        nombre, cliente, modelo = participante
        for _ in range(MAX_PASOS_AGENTE):
            self._chk()
            self._estado(t_fmt("{} piensa...", nombre))
            resp = self._crear(
                cliente, model=modelo, messages=mensajes,
                tools=TOOLS + mcp.esquemas(), tool_choice="auto", temperature=0.3,
            )
            msg = resp.choices[0].message
            if not msg.tool_calls:
                contenido = msg.content or ""
                if _RE_TOOL_TEXTO.search(contenido):
                    # El proveedor devolvió el tool-call como texto plano.
                    # Se trata igual que el error "inline tool-call": el
                    # respaldo reintenta sin herramientas y sin enseñar
                    # etiquetas <function> al usuario.
                    raise RuntimeError(
                        "unparseable inline tool-call: " + contenido[:200])
                return self._limpiar_tool_calls_en_texto(contenido) or t("(sin respuesta)")

            if msg.content and msg.content.strip():
                self.ui.ui_pensando(msg.content.strip())

            mensajes.append({
                "role": "assistant",
                "content": msg.content or "",
                "tool_calls": [
                    {
                        "id": c.id,
                        "type": "function",
                        "function": {
                            "name": c.function.name,
                            "arguments": c.function.arguments or "{}",
                        },
                    }
                    for c in msg.tool_calls
                ],
            })

            for call in msg.tool_calls:
                nombre_fn = call.function.name
                try:
                    args = json.loads(call.function.arguments or "{}")
                    if not isinstance(args, dict):
                        raise ValueError(t("args deben ser objeto"))
                    resultado = self.ejecutar_herramienta(nombre_fn, args)
                except Detenido:
                    raise
                except (ValueError, json.JSONDecodeError) as e:
                    resultado = t_fmt("Error: argumentos inválidos: {}", e)
                    self.ui.ui_llamada(nombre_fn, {})
                    self.ui.ui_resultado(resultado)
                mensajes.append({
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": str(resultado),
                })

        raise Relevo(
            de=nombre,
            reason="max_steps",
            state=t_fmt("{} agotó {} pasos. Última acción: {}",
                  nombre, MAX_PASOS_AGENTE,
                  self.acciones[-1]['action'] if self.acciones else t('ninguna')),
            siguiente=[t("revisar el estado real en disco antes de reintentar")],
        )

    def agente_con_respaldo(self, orden, mensajes):
        """Cadena de relevo: si uno se bloquea, el siguiente hereda el testigo.

        El relevo no se deja en el cajón para el turno siguiente: se emite en
        disco y se inyecta en el system prompt del siguiente participante
        dentro del mismo turno.
        """
        relevo_inyectado = ""
        ultimo_error = ""

        for i, participante in enumerate(orden):
            nombre = participante[0]
            self._tools_ejecutadas = 0

            copia = [dict(m) for m in mensajes]
            if relevo_inyectado:
                copia[0] = dict(copia[0])
                copia[0]["content"] = (
                    str(copia[0].get("content", "")) + "\n\n" + relevo_inyectado
                )

            try:
                return self.agente(participante, copia), nombre
            except Detenido:
                raise
            except Relevo as r:
                # El agente se quedó sin pasos: no es un fallo del proveedor.
                self.fallos[nombre] = t_fmt("relevo: {}", r.reason)
                ultimo_error = str(r)
                relevo_inyectado = self._pasar_testigo(
                    de=nombre, reason=r.reason, state=r.state,
                    siguiente=r.siguiente, orden=orden, indice=i,
                )
            except Exception as e:
                tipo_tools = providers.clasificar_error_tools(e)
                if tipo_tools and self._tools_ejecutadas == 0:
                    # El modelo no ha tocado la PC todavía: degradar a chat es
                    # seguro y evita mostrar un error técnico al usuario.
                    if tipo_tools == "unsupported":
                        providers.marcar_tools(providers.id_por_nombre(nombre), False)
                    self._aviso(t_fmt(
                        "{} no pudo usar herramientas. Sigo en modo chat.", nombre))
                    texto = self.llamar_texto(
                        participante,
                        self._mensajes_sin_tools(copia, nombre),
                    )
                    if texto:
                        self.fallos.pop(nombre, None)
                        return (self._limpiar_tool_calls_en_texto(texto)
                                or t("(sin respuesta)")), nombre

                self.fallos[nombre] = providers.mensaje_error(e)
                ultimo_error = providers.mensaje_error(e)
                agotado = self._marcar_agotado(nombre, e)
                if i + 1 < len(orden):
                    motivo = t("llegó a su límite o se quedó sin cuota") if agotado else t("falló")
                    self._aviso(
                        t_fmt("{} {}. Sigo con {} con el mismo contexto de este chat.",
                              nombre, motivo, orden[i + 1][0]))
                if self._tools_ejecutadas > 0:
                    # Falló DESPUÉS de tocar la PC: el estado real ya no es el inicial.
                    relevo_inyectado = self._pasar_testigo(
                        de=nombre, reason="error",
                        state=t_fmt("{} falló tras {} acciones: {}",
                              nombre, self._tools_ejecutadas, str(e)[:150]),
                        siguiente=[t("revisar el estado real en disco antes de reintentar")],
                        orden=orden, indice=i,
                    )
                else:
                    # No tocó nada: no hay estado que heredar, se reintenta limpio.
                    relevo_inyectado = ""

        if relevo_inyectado:
            # Nadie pudo continuar, pero el estado quedó en disco para el usuario.
            return (
                t_fmt("Me quedé bloqueado y dejé el relevo en disco ({}\\inbox). Último error: {}. Di «continúa» y lo retomo desde ahí.",
                      handoff.BASE, ultimo_error),
                "relevo"
            )

        raise RuntimeError(
            t("Todos fallaron: ") + "; ".join(f"{k}: {v}" for k, v in self.fallos.items())
        )

    def _pasar_testigo(self, de, reason, state, siguiente, orden, indice):
        """Emite el handoff y devuelve el bloque a inyectar en el siguiente agente."""
        hay_relevo = indice + 1 < len(orden)
        siguiente_agente = orden[indice + 1][0] if hay_relevo else t("usuario")
        ruta = self.emitir_relevo(
            reason=reason, state=state, siguiente=siguiente,
            de=de, para=siguiente_agente,
        )
        if not ruta:
            return ""
        bloque = handoff.bloque_de_archivo(ruta)
        if hay_relevo:
            # Ya lo tengo en la mano: lo reclamo para que no se reinyecte en el
            # turno siguiente como si siguiera pendiente.
            handoff.reclamar(ruta)
            self._aviso(
                t_fmt("Relevo {} -> {} ({}). Sigo con el testigo.", de, siguiente_agente, reason)
            )
        else:
            # Nadie más en la cadena: queda en inbox, visible para el usuario.
            self._aviso(
                t_fmt("Relevo {} sin destinatario ({}). Queda en inbox.", de, reason)
            )
        return bloque

    def clasificar(self, texto, hay_archivo):
        if hay_archivo:
            return "ACCION"
        if len(texto) > 400:
            return "COMPLEJA"
        limpio = _norm(texto)
        if _re_compleja().search(limpio):
            return "COMPLEJA"
        if _re_accion().search(limpio):
            return "ACCION"
        baratos = providers.para_chat_simple()
        if not baratos:
            return "SIMPLE"
        # No gastar otra llamada (ni 30-60 s con proveedores gratuitos) para
        # clasificar un saludo o una frase corta. Si hace falta actuar, el
        # propio chat simple devolverá [[ACCION]] y se reintenta como acción.
        if len(texto) <= 160:
            return "SIMPLE"
        respuesta = self.llamar_texto(baratos[0], [
            {"role": "system", "content": t("Responde SOLO: SIMPLE, ACCION o COMPLEJA.")},
            {"role": "user", "content": texto},
        ], temperature=0)
        if not respuesta:
            return "ACCION"
        r = _norm(respuesta)
        if "compleja" in r or "complex" in r:
            return "COMPLEJA"
        if "simple" in r:
            return "SIMPLE"
        return "ACCION"

    def _ordenar_simple(self, candidatos):
        """Ordena proveedores para chat simple (los agotados al final)."""
        return self._ordenar(candidatos)

    def responder_simple(self, contenido, puede_actuar=True):
        self._estado(t("Respuesta simple..."))
        if puede_actuar:
            extra = t(
                "Sin herramientas. Si hace falta actuar en la PC, responde solo [[ACCION]]. "
                "Si es charla, responde normal.")
        else:
            extra = t(
                "Sin herramientas: solo conversas. Si te piden actuar en la PC, explica "
                "que para eso el usuario debe activar DeepSeek o Gemini en «⚙ Proveedores».")
        candidatos = providers.para_chat_simple()
        if not candidatos:
            raise self._sin_proveedores()
        candidatos = self._ordenar_simple(candidatos)
        for i, p in enumerate(candidatos):
            self._chk()
            texto = self.llamar_texto(p, self.mensajes_base(contenido, extra))
            if texto:
                if puede_actuar and ("[[ACCION]]" in texto.upper()
                                     or "[[ACTION]]" in texto.upper()):
                    return None
                return (self._limpiar_tool_calls_en_texto(texto)
                        or t("(sin respuesta)")), t_fmt("AUTO · simple · {}", p[0])
            if i + 1 < len(candidatos):
                self._aviso(
                    t_fmt("{} no respondió. Sigo con {} con el mismo contexto de este chat.",
                          p[0], candidatos[i + 1][0]))
        raise RuntimeError(t("Ningún proveedor respondió"))

    def responder_accion(self, contenido):
        texto, quien = self.agente_con_respaldo(self._orden_accion(), self.mensajes_base(contenido))
        return texto, t_fmt("AUTO · agente · {}", quien)

    def en_paralelo(self, tareas):
        resultados = {}

        def correr(k, fn):
            resultados[k] = fn()

        hilos = [threading.Thread(target=correr, args=(k, f), daemon=True) for k, f in tareas]
        for h in hilos:
            h.start()
        for h in hilos:
            h.join()
        return resultados

    def debatir(self, contenido, ver):
        self._chk()
        parts = providers.participantes()
        self._estado(t("Debate · propuestas..."))
        instruccion = t("Debate entre modelos. Propón solución completa sin herramientas.")
        base = self.mensajes_base(contenido, instruccion)
        propuestas = self.en_paralelo([
            (p[0], lambda p=p: self.llamar_texto(p, base)) for p in parts
        ])
        propuestas = {k: v for k, v in propuestas.items() if v}
        if not propuestas:
            raise RuntimeError(t("Debate vacío"))

        if ver:
            for nombre_prop, texto_prop in propuestas.items():
                self._debate(f"{nombre_prop} propone", texto_prop)

        for ronda in range(DEBATE_RONDAS_CRITICA):
            self._chk()
            if len(propuestas) < 2:
                break
            self._estado(t_fmt("Debate · mejora {}...", ronda + 2))
            actuales = dict(propuestas)

            def mejorar(p):
                if p[0] not in actuales:
                    return None
                ajenas = "\n\n".join(
                    f"--- {n} ---\n{t}" for n, t in actuales.items() if n != p[0]
                )
                msgs = self.mensajes_base(contenido, t("Debate: mejora tu propuesta."))
                msgs.append({"role": "assistant", "content": actuales[p[0]]})
                msgs.append({
                    "role": "user",
                    "content": t_fmt("Otras propuestas:\n{}\n\nEscribe VERSIÓN MEJORADA:", ajenas),
                })
                return self.llamar_texto(p, msgs)

            mejoradas = self.en_paralelo([
                (p[0], lambda p=p: mejorar(p)) for p in parts
            ])
            for nombre_prop, texto_mejorado in mejoradas.items():
                if texto_mejorado:
                    if "VERSIÓN MEJORADA:" in texto_mejorado or "IMPROVED VERSION:" in texto_mejorado:
                        texto_mejorado = (texto_mejorado.split("VERSIÓN MEJORADA:", 1)[-1]
                                          .split("IMPROVED VERSION:", 1)[-1].strip()
                                          or texto_mejorado)
                    propuestas[nombre_prop] = texto_mejorado

        versiones = "\n\n".join(f"--- {n} ---\n{t}" for n, t in propuestas.items())
        msgs = self.mensajes_base(
            t_fmt("Petición:\n{}\n\nVersiones:\n{}", contenido, versiones),
            t("Sintetiza y ejecuta con herramientas si hace falta. No menciones el debate."),
        )
        texto, quien = self.agente_con_respaldo(self._orden_accion(), msgs)
        return texto, t_fmt("AUTO · debate · agente: {}", quien)

    def responder_manual(self, modo, contenido):
        p = providers.por_nombre(modo)
        if p is None:
            raise RuntimeError(
                t_fmt("«{}» no está activo. Revísalo en «⚙ Proveedores».", modo))
        if p in providers.ejecutores() and p[0] not in self._sin_tools:
            texto, _ = self.agente_con_respaldo([p], self.mensajes_base(contenido))
            return texto, t_fmt("{} · agente", p[0])
        texto = self.llamar_texto(
            p, self.mensajes_base(contenido, t("Sin herramientas: solo conversas.")))
        if not texto:
            raise RuntimeError(t_fmt("{} no respondió: {}", p[0], self.fallos.get(p[0], '')))
        return texto, t_fmt("{} · solo chat", p[0])

    def procesar(self, texto, contenido, texto_hist, hay_archivo, modo, ver):
        self.fallos = {}
        self.tarea_actual = texto.strip()[:200]
        self.acciones = []
        self.ultimo_error = ""
        self._relevo_reclamado = False
        from core.logging import registrar_error, log_evento
        try:
            if not providers.participantes():
                raise self._sin_proveedores()
            if modo == "AUTO" and not self._ejecutores_disponibles():
                respuesta, meta = self.responder_simple(contenido, puede_actuar=False)
            elif modo == "AUTO":
                self._estado(t("Analizando..."))
                nivel = self.clasificar(texto, hay_archivo)
                self._chk()
                resultado = None
                if nivel == "SIMPLE":
                    resultado = self.responder_simple(contenido)
                    if resultado is None:
                        nivel = "ACCION"
                if resultado is None:
                    multiples = len(providers.participantes()) >= 2
                    if multiples and (nivel == "COMPLEJA" or (nivel == "ACCION" and ACCIONES_VAN_AL_DEBATE)):
                        resultado = self.debatir(contenido, ver)
                    else:
                        resultado = self.responder_accion(contenido)
                respuesta, meta = resultado
            else:
                respuesta, meta = self.responder_manual(modo, contenido)

            self.guardar_historial(texto_hist, respuesta)
            return respuesta, meta, dict(self.fallos)
        except Exception as e:
            # Registrar error con contexto y traceback
            from core.logging import obtener_logger, registrar_error, log_evento
            logger = obtener_logger()
            info = registrar_error(e, f"procesar(modo={modo}, hay_archivo={hay_archivo})")
            log_evento("error_procesar", exception_type=type(e).__name__, modo=modo)
            # Re-lanzar para que sea manejado por el chiamador
            raise