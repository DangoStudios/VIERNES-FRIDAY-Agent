"""Telemetría anónima y OPCIONAL (apagada hasta que la persona la acepte).

Qué se envía: un ID aleatorio de instalación, versión de la app, versión de
Windows y contadores de uso (qué proveedor, si funcionó, cuánto tardó, qué
tipo de error). Qué NUNCA se envía: mensajes, respuestas, rutas, nombres de
archivo, comandos de PowerShell, nombre de usuario/PC ni API keys.
"""
import atexit
import json
import os
import platform
import re
import threading
import time
import urllib.request
import uuid

from core.config import CFG, guardar_config

APP_VERSION = "0.1.0"
# Cambia esto por tu endpoint (ver netlify/functions/telemetry.js).
ENDPOINT = os.environ.get("FRIDAY_TELEMETRIA_URL",
                          "https://TU-SITIO.netlify.app/.netlify/functions/telemetry")

EVENTOS = {"app_inicio", "app_cierre", "proveedor_probado", "mensaje",
           "herramienta", "error", "relevo"}
PROPS = {"proveedor", "ok", "tools", "modo", "nivel", "ms", "tipo",
         "herramienta", "sesion_seg", "pasos"}
_RE_TXT = re.compile(r"[^a-z0-9_.\-]")
MAX_COLA = 200
INTERVALO = 60

_cola: list[dict] = []
_lock = threading.Lock()
_inicio = time.time()
_hilo = None


def _cfg() -> dict:
    return CFG.setdefault("telemetria", {})


def configurada() -> bool:
    return ENDPOINT.startswith("https://") and "TU-SITIO" not in ENDPOINT


def decidido() -> bool:
    return "activa" in _cfg()


def activa() -> bool:
    return bool(_cfg().get("activa")) and configurada()


def activar(valor: bool) -> None:
    c = _cfg()
    c["activa"] = bool(valor)
    if valor and not c.get("id"):
        c["id"] = str(uuid.uuid4())          # aleatorio, no ligado a ti
    if not valor:
        c.pop("id", None)                    # al apagar, se olvida el ID
        with _lock:
            _cola.clear()
    guardar_config(CFG)
    if valor:
        evento("app_inicio")
        _arrancar_hilo()


def _limpiar(props: dict) -> dict:
    limpio = {}
    for k, v in props.items():
        if k not in PROPS:
            continue
        if isinstance(v, bool) or isinstance(v, (int, float)):
            limpio[k] = v
        elif isinstance(v, str):
            limpio[k] = _RE_TXT.sub("", v.lower())[:40]
    return limpio


def evento(nombre: str, **props) -> None:
    if not activa() or nombre not in EVENTOS:
        return
    with _lock:
        _cola.append({"e": nombre, "t": int(time.time()), "p": _limpiar(props)})
        del _cola[:-MAX_COLA]
    _arrancar_hilo()


def tipo_error(exc: Exception) -> str:
    """Solo el nombre de la clase del error; jamás su mensaje."""
    return type(exc).__name__


def _payload(eventos: list[dict]) -> dict:
    return {
        "v": 1,
        "install_id": _cfg().get("id", ""),
        "app": APP_VERSION,
        "os": f"{platform.system()}-{platform.release()}",
        "eventos": eventos,
    }


def _enviar(eventos: list[dict]) -> bool:
    if not eventos or not activa():
        return True
    try:
        req = urllib.request.Request(
            ENDPOINT, data=json.dumps(_payload(eventos)).encode("utf-8"),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=5):
            return True
    except Exception:
        return False      # sin internet o servidor caído: se reintenta luego


def vaciar() -> None:
    with _lock:
        lote = list(_cola)
        _cola.clear()
    if lote and not _enviar(lote):
        with _lock:
            _cola[:0] = lote
            del _cola[:-MAX_COLA]


def _bucle():
    while True:
        time.sleep(INTERVALO)
        if not activa():
            continue
        vaciar()


def _arrancar_hilo():
    global _hilo
    if _hilo is None and activa():
        _hilo = threading.Thread(target=_bucle, daemon=True)
        _hilo.start()


def cerrar() -> None:
    evento("app_cierre", sesion_seg=int(time.time() - _inicio))
    vaciar()


def iniciar() -> None:
    """Llamar una vez al abrir la app."""
    if activa():
        evento("app_inicio")
        _arrancar_hilo()
        atexit.register(cerrar)


def ms_bucket(ms: float) -> int:
    """Redondea a 100 ms para no registrar tiempos exactos."""
    return int(round(ms / 100.0) * 100)
