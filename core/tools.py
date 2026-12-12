import os
import re
import fnmatch
import subprocess
import urllib.request

from core.config import CFG
from core.memory import cargar_memoria, guardar_memoria, recordar, olvidar
from core.i18n import t, t_fmt

MAX_SALIDA = 12000
IGNORAR_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", ".idea", ".vscode"}


def _carpeta_inicial():
    candidata = cargar_memoria().get("carpeta_trabajo") or CFG.get("carpeta_trabajo")
    if candidata and os.path.isdir(candidata):
        return candidata
    return os.path.expanduser("~")


WORKDIR = _carpeta_inicial()


def set_workdir(ruta: str):
    global WORKDIR
    WORKDIR = ruta
    memoria = cargar_memoria()
    memoria["carpeta_trabajo"] = ruta
    guardar_memoria(memoria)


def _ruta(ruta: str) -> str:
    ruta = os.path.expandvars(os.path.expanduser(ruta or "."))
    if not os.path.isabs(ruta):
        ruta = os.path.join(WORKDIR, ruta)
    return os.path.normpath(ruta)


def _cortar(texto: str, limite: int = MAX_SALIDA) -> str:
    if len(texto) <= limite:
        return texto
    mitad = limite // 2
    return texto[:mitad] + f"\n[... {len(texto) - limite} caracteres omitidos ...]\n" + texto[-mitad:]


def _es_binario(ruta: str) -> bool:
    try:
        with open(ruta, "rb") as f:
            return b"\0" in f.read(2048)
    except Exception:
        return False


def powershell(comando: str, timeout: int = 60) -> str:
    try:
        timeout = max(1, min(int(timeout or 60), 600))
        ps = ("[Console]::OutputEncoding=[Text.Encoding]::UTF8; "
              "$ProgressPreference='SilentlyContinue'; " + comando)
        r = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=timeout, cwd=WORKDIR, stdin=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        salida = ((r.stdout or "") + (r.stderr or "")).strip()
        if r.returncode != 0:
            salida = t_fmt("[código de salida {}]\n{}", r.returncode, salida)
        return _cortar(salida) or t("(comando ejecutado, sin salida)")
    except subprocess.TimeoutExpired:
        return t_fmt("Error: el comando superó el tiempo límite de {} s.", timeout)
    except Exception as e:
        return t_fmt("Error: {}", e)


def read_file(ruta: str, inicio: int = 1, limite: int = 2000) -> str:
    try:
        p = _ruta(ruta)
        if os.path.isdir(p):
            return t_fmt("Error: {} es una carpeta; usa list_dir.", p)
        if _es_binario(p):
            return t_fmt("Error: {} parece un archivo binario.", p)
        inicio = max(1, int(inicio or 1))
        limite = max(1, int(limite or 2000))
        with open(p, "r", encoding="utf-8", errors="replace") as f:
            lineas = f.readlines()
        total = len(lineas)
        trozo = lineas[inicio - 1: inicio - 1 + limite]
        if not trozo:
            return t_fmt("(el archivo tiene {} líneas; no hay nada desde la línea {})", total, inicio)
        salida = "".join(
            f"{inicio + i:>5}\t{l.rstrip(chr(10)).rstrip(chr(13))}\n" for i, l in enumerate(trozo)
        )
        if inicio - 1 + limite < total:
            salida += t_fmt("[... {} líneas; usa inicio={} para seguir ...]\n", total, inicio + limite)
        return _cortar(salida, 30000)
    except Exception as e:
        return t_fmt("Error: {}", e)


def write_file(ruta: str, contenido: str) -> str:
    try:
        p = _ruta(ruta)
        parent = os.path.dirname(p)
        if parent:
            os.makedirs(parent, exist_ok=True)
        existia = os.path.exists(p)
        with open(p, "w", encoding="utf-8") as f:
            f.write(contenido)
        return t_fmt("{}: {} ({} caracteres)",
                      t("Archivo sobrescrito") if existia else t("Archivo creado"),
                      p, len(contenido))
    except Exception as e:
        return t_fmt("Error: {}", e)


def edit_file(ruta: str, buscar: str, reemplazar: str, reemplazar_todo: bool = False) -> str:
    try:
        p = _ruta(ruta)
        if not os.path.isfile(p):
            return t_fmt("Error: no existe el archivo {}", p)
        with open(p, "r", encoding="utf-8", newline="") as f:
            texto = f.read()
        if "\r\n" in texto and "\r\n" not in buscar:
            buscar = buscar.replace("\n", "\r\n")
            reemplazar = reemplazar.replace("\n", "\r\n")
        if not buscar:
            return t("Error: 'buscar' no puede estar vacío.")
        n = texto.count(buscar)
        if n == 0:
            return t("Error: no encontré ese texto exacto. Usa read_file y copia el fragmento tal cual.")
        if n > 1 and not reemplazar_todo:
            return t_fmt("Error: ese texto aparece {} veces. Más contexto o reemplazar_todo=true.", n)
        nuevo = texto.replace(buscar, reemplazar) if reemplazar_todo else texto.replace(buscar, reemplazar, 1)
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write(nuevo)
        return t_fmt("Editado {}: {} reemplazo(s).", p, n if reemplazar_todo else 1)
    except Exception as e:
        return t_fmt("Error: {}", e)


def list_dir(ruta: str = ".") -> str:
    try:
        p = _ruta(ruta)
        entradas = sorted(os.scandir(p), key=lambda e: (not e.is_dir(), e.name.lower()))
        if not entradas:
            return t_fmt("{}\n(carpeta vacía)", p)
        lineas = [p]
        for e in entradas[:300]:
            if e.is_dir():
                lineas.append(f"[DIR]  {e.name}")
            else:
                try:
                    lineas.append(f"       {e.name}  ({e.stat().st_size} B)")
                except OSError:
                    lineas.append(f"       {e.name}")
        if len(entradas) > 300:
            lineas.append(t_fmt("[... {} más ...]", len(entradas) - 300))
        return "\n".join(lineas)
    except Exception as e:
        return t_fmt("Error: {}", e)


def glob(patron: str, ruta: str = ".") -> str:
    try:
        from pathlib import Path
        base = Path(_ruta(ruta))
        archivos = [
            p for p in base.glob(patron)
            if not any(parte in IGNORAR_DIRS for parte in p.parts)
        ]
        archivos.sort(key=lambda p: p.stat().st_mtime if p.exists() else 0, reverse=True)
        if not archivos:
            return t("Sin coincidencias.")
        salida = "\n".join(str(p) for p in archivos[:200])
        if len(archivos) > 200:
            salida += t_fmt("\n[... {} más ...]", len(archivos) - 200)
        return salida
    except Exception as e:
        return t_fmt("Error: {}", e)


def grep(patron: str, ruta: str = ".", glob: str = "*") -> str:
    try:
        rx = re.compile(patron, re.IGNORECASE)
    except re.error as e:
        return t_fmt("Error: expresión regular inválida: {}", e)
    try:
        base = _ruta(ruta)
        archivos = [base] if os.path.isfile(base) else []
        if not archivos:
            for raiz, dirs, nombres in os.walk(base):
                dirs[:] = [d for d in dirs if d not in IGNORAR_DIRS]
                archivos += [os.path.join(raiz, n) for n in nombres if fnmatch.fnmatch(n, glob)]
        resultados = []
        for archivo in archivos:
            try:
                if os.path.getsize(archivo) > 2_000_000 or _es_binario(archivo):
                    continue
                with open(archivo, "r", encoding="utf-8", errors="ignore") as f:
                    for n, linea in enumerate(f, 1):
                        if rx.search(linea):
                            resultados.append(f"{archivo}:{n}: {linea.strip()[:200]}")
                            if len(resultados) >= 100:
                                return "\n".join(resultados) + t("\n[... límite de 100 ...]")
            except OSError:
                continue
        return "\n".join(resultados) or t("Sin coincidencias.")
    except Exception as e:
        return t_fmt("Error: {}", e)


def web_search(consulta: str, max_resultados: int = 5) -> str:
    try:
        try:
            from ddgs import DDGS
        except ImportError:
            from duckduckgo_search import DDGS
    except ImportError:
        return t("Falta librería de búsqueda. Instala: pip install ddgs")
    try:
        resultados = DDGS().text(consulta, max_results=int(max_resultados or 5))
        if not resultados:
            return t("Sin resultados.")
        return "\n\n".join(
            f"{r.get('title', '')}\n{r.get('href', '')}\n{r.get('body', '')}" for r in resultados
        )
    except Exception as e:
        return t_fmt("Error en la búsqueda: {}", e)


def web_fetch(url: str) -> str:
    if not url.lower().startswith(("http://", "https://")):
        return t("Error: la URL debe empezar con http:// o https://")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 VIERNES"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = resp.read(500_000).decode("utf-8", errors="ignore")
        html = re.sub(r"(?is)<(script|style|noscript).*?</\1>", " ", html)
        texto = re.sub(r"(?s)<[^>]+>", " ", html)
        texto = re.sub(r"\s+", " ", texto).strip()
        return texto[:10000] or t("(página sin texto)")
    except Exception as e:
        return t_fmt("Error: {}", e)


def clipboard(accion: str, texto: str = "") -> str:
    try:
        import pyperclip
        if accion == "leer":
            return pyperclip.paste() or t("(portapapeles vacío)")
        if accion == "escribir":
            pyperclip.copy(texto)
            return t("Texto copiado al portapapeles.")
        return t("Error: accion debe ser 'leer' o 'escribir'.")
    except Exception as e:
        return t_fmt("Error: {}", e)


def notify(titulo: str, mensaje: str) -> str:
    try:
        from plyer import notification
        notification.notify(title=titulo, message=mensaje, app_name="VIERNES", timeout=5)
        return t("Notificación enviada.")
    except Exception as e:
        return t_fmt("Error: {}", e)


def handoff_ver() -> str:
    """Muestra los relevos pendientes de otro agente, ya verificados en disco."""
    try:
        from core import handoff
    except ImportError:
        return t("Error: no se pudo importar core.handoff.")
    pend = handoff.pendientes()
    if not pend:
        return t("Sin relevos pendientes en el inbox.")
    partes = [handoff.resumen(), ""]
    for ruta, datos in pend:
        if datos is None:
            partes.append(t_fmt("{}: JSON ilegible.", os.path.basename(ruta)))
            continue
        checks = handoff.verificar(datos)
        partes.append(t_fmt("--- {} ---", os.path.basename(ruta)))
        partes.append(t_fmt("de {} · motivo {} · {}", datos.get('from'), datos.get('reason'), datos.get('ts')))
        partes.append(t_fmt("tarea: {}", datos.get('task')))
        partes.append(t_fmt("estado: {}", datos.get('state')))
        for c in checks:
            partes.append(t_fmt("  [{}] {}", t("OK") if c['exists'] else t("FALTA"), c['path']))
        if datos.get("next"):
            partes.append(t("siguiente: ") + " | ".join(str(x) for x in datos["next"]))
        if datos.get("ask"):
            partes.append(t("pregunta: ") + " | ".join(str(x) for x in datos["ask"]))
    return "\n".join(partes)


def handoff_emitir(task: str, reason: str = "blocked", state: str = "",
                   siguiente: str = "", ask: str = "", avoid: str = "") -> str:
    """Deja un relevo en disco para que otro agente continúe la tarea."""
    try:
        from core import handoff
    except ImportError:
        return t("Error: no se pudo importar core.handoff.")
    validos = ("blocked", "error", "max_steps", "needs_decision", "done")
    if reason not in validos:
        return t_fmt("Error: reason debe ser uno de {}.", ", ".join(validos))
    ruta = handoff.emitir(
        task=task, reason=reason, state=state,
        siguiente=[s.strip() for s in siguiente.split("|") if s.strip()],
        ask=[s.strip() for s in ask.split("|") if s.strip()],
        avoid=[s.strip() for s in avoid.split("|") if s.strip()],
    )
    return t_fmt("Relevo creado: {}", ruta)


def _tool(nombre, descripcion, props=None, requeridos=None):
    return {
        "type": "function",
        "function": {
            "name": nombre,
            "description": descripcion,
            "parameters": {"type": "object", "properties": props or {}, "required": requeridos or []},
        },
    }


S = {"type": "string"}
I = {"type": "integer"}
B = {"type": "boolean"}

TOOLS = [
    _tool("powershell", t("Ejecuta PowerShell en la carpeta de trabajo."),
          {"comando": S, "timeout": I}, ["comando"]),
    _tool("read_file", t("Lee un archivo de texto."),
          {"ruta": S, "inicio": I, "limite": I}, ["ruta"]),
    _tool("write_file", t("Crea o sobrescribe un archivo."),
          {"ruta": S, "contenido": S}, ["ruta", "contenido"]),
    _tool("edit_file", t("Reemplaza texto exacto en un archivo."),
          {"ruta": S, "buscar": S, "reemplazar": S, "reemplazar_todo": B},
          ["ruta", "buscar", "reemplazar"]),
    _tool("list_dir", t("Lista una carpeta."), {"ruta": S}),
    _tool("glob", t("Busca archivos por patrón."), {"patron": S, "ruta": S}, ["patron"]),
    _tool("grep", t("Busca texto en archivos."), {"patron": S, "ruta": S, "glob": S}, ["patron"]),
    _tool("web_search", t("Busca en internet."), {"consulta": S, "max_resultados": I}, ["consulta"]),
    _tool("web_fetch", t("Lee el texto de una URL."), {"url": S}, ["url"]),
    _tool("clipboard", t("Lee o escribe el portapapeles."),
          {"accion": {"type": "string", "enum": ["leer", "escribir"]}, "texto": S}, ["accion"]),
    _tool("notify", t("Notificación de Windows."), {"titulo": S, "mensaje": S}, ["titulo", "mensaje"]),
    _tool("recordar", t("Guarda un hecho en memoria."), {"hecho": S}, ["hecho"]),
    _tool("olvidar", t("Borra hechos de memoria."), {"hecho": S}, ["hecho"]),
    _tool("todo_write", t("Actualiza el plan de tareas (lista completa)."),
          {"tareas": {"type": "array", "items": {"type": "object", "properties": {
              "tarea": S,
              "estado": {"type": "string", "enum": ["pendiente", "en_progreso", "hecha"]},
          }, "required": ["tarea", "estado"]}}}, ["tareas"]),
    _tool("listar_skills", t("Lista skills .md disponibles."), {}),
    _tool("usar_skill", t("Carga una skill por nombre; parametro opcional."),
          {"nombre_skill": S, "parametro": S}, ["nombre_skill"]),
    _tool("handoff_ver",
          t("Muestra los relevos pendientes que dejó otro agente (Coarena), "
          "verificados contra el disco."), {}),
    _tool("handoff_emitir",
          t("Deja un relevo en disco para que otro agente continúe. Separa varios "
          "elementos con '|'."),
          {"task": S, "reason": S, "state": S, "siguiente": S, "ask": S, "avoid": S},
          ["task"]),
]

FUNCIONES = {
    "powershell": powershell,
    "read_file": read_file,
    "write_file": write_file,
    "edit_file": edit_file,
    "list_dir": list_dir,
    "glob": glob,
    "grep": grep,
    "web_search": web_search,
    "web_fetch": web_fetch,
    "clipboard": clipboard,
    "notify": notify,
    "recordar": recordar,
    "olvidar": olvidar,
    "handoff_ver": handoff_ver,
    "handoff_emitir": handoff_emitir,
}

CLAVE_RESUMEN = {
    "powershell": "comando", "read_file": "ruta", "write_file": "ruta", "edit_file": "ruta",
    "list_dir": "ruta", "glob": "patron", "grep": "patron", "web_search": "consulta",
    "web_fetch": "url", "clipboard": "accion", "notify": "titulo", "recordar": "hecho",
    "olvidar": "hecho", "usar_skill": "nombre_skill",
    "handoff_emitir": "task", "handoff_ver": "task",
}

SEGURAS = {
    "read_file", "list_dir", "glob", "grep", "web_search", "web_fetch",
    "todo_write", "recordar", "olvidar", "clipboard", "notify",
    "listar_skills", "usar_skill", "handoff_ver", "handoff_emitir",
}

RE_PELIGROSO = re.compile(
    r"(?i)(format-volume|\bformat\s+[a-z]:|diskpart|bcdedit|reg\s+delete|\bshutdown\b|stop-computer|"
    r"restart-computer|cipher\s+/w|remove-item\b.*-recurse|\brd\s+/s|\brmdir\s+/s|\bdel\s+/[sfq]|"
    r"clear-disk|remove-partition|set-executionpolicy|invoke-expression|\biex\b|downloadstring)"
)
