"""Protocolo de relevo Coarena <-> VIERNES.

El estado vive en disco, no en la memoria del agente. Nada se da por cierto
si no está verificado con os.path.exists.

Flujo:
  1. Coarena (u otro agente) falla / se queda sin pasos / necesita decisión.
  2. Escribe un JSON en inbox\\  (a mano o con tools\\New-Handoff.ps1).
  3. VIERNES, al construir el system prompt, llama a contexto_para_prompt():
     lee el handoff, VERIFICA cada ruta contra el disco y lo inyecta.
  4. Cuando VIERNES actúa sobre él, llama a reclamar() -> consumed\\.
  5. Si VIERNES mismo se rompe, emitir() deja el relevo para el siguiente.
"""

import hashlib
import json
import os
import re
from datetime import datetime

from core.i18n import t, t_fmt

BASE = os.path.join(os.path.expanduser("~"), ".agent-handoff")
INBOX = os.path.join(BASE, "inbox")
CONSUMIDO = os.path.join(BASE, "consumed")
JOURNAL = os.path.join(BASE, "journal.jsonl")
LOG = os.path.join(BASE, "log.txt")

RE_RUTA = re.compile(r"[A-Za-z]:\\[^\s\",;]+")
MAX_CONTEXTO = 2500
MAX_RELEVOS_EN_PROMPT = 3


# ---------------------------------------------------------------- utilidades

def _asegurar():
    for d in (BASE, INBOX, CONSUMIDO, os.path.join(BASE, "tools")):
        os.makedirs(d, exist_ok=True)


def _iso():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def registrar(evento, resultado, detalle, agente="viernes"):
    """Una línea en log.txt (legible) y otra en journal.jsonl (máquina)."""
    _asegurar()
    ts = datetime.now()
    linea = "{0} | {1} | {2:<5} | {3}".format(
        ts.strftime("%Y-%m-%d %H:%M:%S"), agente, resultado, detalle
    )
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(linea + "\n")
        with open(JOURNAL, "a", encoding="utf-8") as f:
            f.write(json.dumps({
                "ts": _iso(), "agent": agente, "event": evento,
                "result": resultado, "detail": str(detalle)[:400],
            }, ensure_ascii=False) + "\n")
    except OSError:
        pass
    return linea


# ------------------------------------------------------------------ emisión

def emitir(task, reason="blocked", state="", last_verified="", done=None,
           failed=None, avoid=None, siguiente=None, ask=None, context="",
           de="viernes", para="coarena"):
    """Crea un handoff válido en inbox\\. Devuelve la ruta del archivo."""
    _asegurar()
    ts = datetime.now()
    nombre = "handoff-{0}.json".format(ts.strftime("%Y%m%d-%H%M%S"))
    ruta = os.path.join(INBOX, nombre)
    n = 1
    # Comprobar también consumed\: si no, al reclamar un handoff el nombre queda
    # libre y el siguiente lo sobrescribe, perdiendo el historial.
    while os.path.exists(ruta) or os.path.exists(os.path.join(CONSUMIDO, nombre)):
        nombre = "handoff-{0}-{1}.json".format(ts.strftime("%Y%m%d-%H%M%S"), n)
        ruta = os.path.join(INBOX, nombre)
        n += 1

    datos = {
        "from": de,
        "to": para,
        "ts": _iso(),
        "reason": reason,
        "task": task or t("(sin tarea)"),
        "last_verified": last_verified or "",
        "done": done or [],
        "failed": failed or [],
        "state": (state or "")[:400],
        "avoid": avoid or [],
        "next": siguiente or [],
        "pending": siguiente or [],
        "ask": ask or [],
        "context": (context or "")[:200],
    }
    with open(ruta, "w", encoding="utf-8", newline="\n") as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)

    registrar("handoff_created", "OK", "{0} (reason={1})".format(nombre, reason), agente=de)
    return ruta


# ------------------------------------------------------------------ lectura

def pendientes():
    """[(ruta, datos_o_None)] del inbox, más reciente primero."""
    _asegurar()
    salida = []
    try:
        nombres = os.listdir(INBOX)
    except OSError:
        return []
    for nombre in nombres:
        if not nombre.lower().endswith(".json"):
            continue
        ruta = os.path.join(INBOX, nombre)
        datos = None
        try:
            with open(ruta, "r", encoding="utf-8") as f:
                datos = json.load(f)
            if not isinstance(datos, dict):
                datos = None
        except (OSError, ValueError):
            datos = None
        salida.append((ruta, datos))
    salida.sort(key=lambda x: os.path.getmtime(x[0]), reverse=True)
    return salida


def verificar(datos):
    """Comprueba contra el disco cada ruta declarada. No se fía del JSON."""
    rutas = []
    if datos.get("last_verified"):
        rutas.append(str(datos["last_verified"]))
    for campo in ("state", "context"):
        for m in RE_RUTA.finditer(str(datos.get(campo) or "")):
            rutas.append(m.group(0))
    for e in (datos.get("done") or []) + (datos.get("failed") or []):
        if not isinstance(e, dict):
            continue
        texto = str(e.get("evidence") or e.get("error") or "")
        for m in RE_RUTA.finditer(texto):
            rutas.append(m.group(0))

    vistas = []
    for r in rutas:
        # El regex se come la puntuación que sigue a la ruta en una frase.
        r = r.rstrip("\\").rstrip(".,;:)]}\"'")
        if r and r not in vistas:
            vistas.append(r)
    return [{"path": r, "exists": os.path.exists(r)} for r in vistas]


def reclamar(ruta):
    """Mueve el handoff a consumed\\ (un solo consumidor) y lo registra."""
    _asegurar()
    if not os.path.isfile(ruta):
        return t_fmt("Error: no existe {}", ruta)
    destino = os.path.join(CONSUMIDO, os.path.basename(ruta))
    try:
        os.replace(ruta, destino)
    except OSError as e:
        return t_fmt("Error al reclamar: {}", e)
    try:
        with open(destino, "rb") as f:
            h = hashlib.sha256(f.read()).hexdigest()[:16]
    except OSError:
        h = "?"
    registrar("claim", "OK", "{0} hash={1}".format(os.path.basename(ruta), h))
    return t_fmt("Reclamado: {} (hash {})", destino, h)


# ------------------------------------------------------- contexto para el LLM

def _bloque(ruta, datos):
    """Texto legible de un handoff, con sus rutas verificadas contra el disco."""
    nombre = os.path.basename(ruta)
    if datos is None:
        return t_fmt("RELEVO ILEGIBLE: {} (JSON inválido). No lo uses; avisa al usuario.", nombre)

    checks = verificar(datos)
    faltan = [c["path"] for c in checks if not c["exists"]]

    lineas = [
        t_fmt("RELEVO PENDIENTE de {} -> {}", datos.get("from", "?"), datos.get("to", "?")),
        t_fmt("archivo: {} | motivo: {} | {}", nombre, datos.get("reason", "?"), datos.get("ts", "")),
        t_fmt("tarea: {}", datos.get("task", "")),
        t_fmt("estado declarado: {}", datos.get("state", "")),
    ]
    if datos.get("context"):
        lineas.append(t_fmt("contexto: {}", datos["context"]))

    for e in (datos.get("done") or [])[:6]:
        if isinstance(e, dict):
            lineas.append(t_fmt("  hecho: {} -> {}",
                e.get("action", ""), str(e.get("evidence", ""))[:120]))
    for e in (datos.get("failed") or [])[:6]:
        if isinstance(e, dict):
            lineas.append(t_fmt("  fallo: {} -> {}",
                e.get("action", ""), str(e.get("error", ""))[:120]))

    if checks:
        lineas.append(t("verificacion en disco:"))
        for c in checks[:10]:
            lineas.append(t_fmt("  [{}] {}",
                t("OK") if c["exists"] else t("FALTA"), c["path"]))
    if faltan:
        lineas.append(
            t("AVISO: rutas declaradas que NO existen. Ese estado no es fiable; "
              "vuelve a comprobar antes de actuar.")
        )

    if datos.get("avoid"):
        lineas.append(t("no repetir: ") + " | ".join(str(a) for a in datos["avoid"][:5]))
    siguientes = datos.get("next") or datos.get("pending") or []
    if siguientes:
        lineas.append(t("siguiente: ") + " | ".join(str(a) for a in siguientes[:5]))
    if datos.get("ask"):
        lineas.append(t("PREGUNTA AL USUARIO: ") + " | ".join(str(a) for a in datos["ask"][:3]))

    return "\n".join(lineas)


def bloque_de_archivo(ruta):
    """Bloque de un handoff concreto, aunque ya esté en consumed\\.

    Sirve para pasarlo en caliente al siguiente agente del mismo turno, sin
    depender de que siga en el inbox.
    """
    datos = None
    try:
        with open(ruta, "r", encoding="utf-8") as f:
            datos = json.load(f)
        if not isinstance(datos, dict):
            datos = None
    except (OSError, ValueError):
        datos = None
    return (
        t("RELEVO DE OTRO AGENTE (leelo antes de actuar; viene de disco y ya fue "
          "verificado contra el sistema de archivos)\n") + _bloque(ruta, datos)
    )


def contexto_para_prompt():
    """Bloque de texto con los relevos pendientes ya verificados.

    Devuelve "" si no hay nada. Es de solo lectura: no reclama nada, para que
    se pueda llamar en cada turno sin efectos secundarios.
    """
    pend = pendientes()
    if not pend:
        return ""

    bloques = [_bloque(ruta, datos) for ruta, datos in pend[:MAX_RELEVOS_EN_PROMPT]]

    texto = "\n\n".join(bloques)
    if len(texto) > MAX_CONTEXTO:
        texto = texto[:MAX_CONTEXTO] + "\n[... " + t("relevo recortado") + " ...]"

    return (
        t("RELEVO DE OTRO AGENTE (leelo antes de actuar; viene de disco y ya fue "
          "verificado contra el sistema de archivos)\n") + texto
    )


def resumen():
    """Una línea para la UI."""
    pend = pendientes()
    if not pend:
        return t("Relevo: sin handoffs pendientes.")
    partes = []
    for ruta, datos in pend[:5]:
        if datos is None:
            partes.append(t_fmt("{} (ilegible)", os.path.basename(ruta)))
        else:
            partes.append(t_fmt("{} [{}]", os.path.basename(ruta), datos.get("reason", "?")))
    return t_fmt("Relevo: {} pendiente(s) -> {}", len(pend), ", ".join(partes))
