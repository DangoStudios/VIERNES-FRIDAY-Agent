import json
import os

from core.config import MEMORIA_FILE
from core.i18n import t, t_fmt


def cargar_memoria():
    if os.path.exists(MEMORIA_FILE):
        try:
            with open(MEMORIA_FILE, "r", encoding="utf-8") as f:
                datos = json.load(f)
                datos.setdefault("hechos", [])
                return datos
        except Exception:
            pass
    return {"hechos": []}


def guardar_memoria(memoria):
    with open(MEMORIA_FILE, "w", encoding="utf-8") as f:
        json.dump(memoria, f, ensure_ascii=False, indent=2)


def leer_memoria() -> str:
    memoria = cargar_memoria()
    if not memoria["hechos"]:
        return t("Memoria permanente: vacía.")
    return t("Memoria permanente:\n") + "\n".join(f"- {h}" for h in memoria["hechos"])


def recordar(hecho: str) -> str:
    memoria = cargar_memoria()
    if hecho in memoria["hechos"]:
        return t("Ya estaba en memoria.")
    memoria["hechos"].append(hecho)
    guardar_memoria(memoria)
    return t_fmt("Guardado en memoria: {}", hecho)


def olvidar(hecho: str) -> str:
    memoria = cargar_memoria()
    restantes = [h for h in memoria["hechos"] if hecho.lower() not in h.lower()]
    borrados = len(memoria["hechos"]) - len(restantes)
    memoria["hechos"] = restantes
    guardar_memoria(memoria)
    return t_fmt("Olvidados {} hechos.", borrados) if borrados else t("No encontré ese hecho.")
