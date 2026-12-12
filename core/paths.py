"""Rutas de FRIDAY, tanto en desarrollo como empaquetado como .exe.

- recursos_dir(): archivos de solo lectura que vienen con la app (skills/).
- datos_dir():    archivos que la app escribe (config, memoria, audio).
  Empaquetado vive en %APPDATA%\\FRIDAY, porque la carpeta de instalación
  (Program Files) no es escribible sin permisos de administrador.
"""
import os
import sys

FROZEN = bool(getattr(sys, "frozen", False))


def recursos_dir() -> str:
    if FROZEN:
        return getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def datos_dir() -> str:
    if FROZEN or os.environ.get("FRIDAY_USAR_APPDATA"):
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
        carpeta = os.path.join(base, "FRIDAY")
    else:
        carpeta = recursos_dir()
    os.makedirs(carpeta, exist_ok=True)
    return carpeta
