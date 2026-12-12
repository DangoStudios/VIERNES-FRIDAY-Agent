"""Ajustes NO secretos (modelos, URLs, opciones). Las API keys NO viven aquí:
están en el Administrador de credenciales de Windows (core/claves.py)."""
import json
import os

from core.paths import datos_dir, recursos_dir

BASE_DIR = datos_dir()
CONFIG_FILE = os.path.join(BASE_DIR, "config.json")
MEMORIA_FILE = os.path.join(BASE_DIR, "viernes_memoria.json")
# Recursos de solo lectura: en el .exe viven en _MEIPASS.
SKILLS_DIR = os.path.join(recursos_dir(), "skills")
# Skills creadas/instaladas por el usuario: siempre en una carpeta escribible.
# En desarrollo apunta a la misma carpeta del proyecto.
SKILLS_USUARIO_DIR = os.path.join(BASE_DIR, "skills")


def cargar_config() -> dict:
    if not os.path.exists(CONFIG_FILE):
        return {}
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            datos = json.load(f)
        return datos if isinstance(datos, dict) else {}
    except (OSError, ValueError):
        return {}


def guardar_config(datos: dict) -> None:
    """Escritura atómica: nunca deja config.json a medias."""
    tmp = CONFIG_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)
    os.replace(tmp, CONFIG_FILE)


CFG = cargar_config()
