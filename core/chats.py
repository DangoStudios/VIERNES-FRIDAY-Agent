"""Chats guardados: cada conversación vive en su propio archivo JSON.

%APPDATA%\\FRIDAY\\chats\\<id>.json   (o ./chats en desarrollo)
Un chat guardado se puede reabrir y cualquier IA continúa con su contexto.
"""
import json
import os
import re
import threading
import time
import uuid

from core.config import BASE_DIR
from core.i18n import t, es_ingles

CARPETA = os.path.join(BASE_DIR, "chats")

def _titulo_nuevo():
    return t("Chat nuevo")

_lock = threading.Lock()
MAX_MENSAJES = 600            # lo más viejo se recorta al guardar
_RE_ID = re.compile(r"[0-9a-f]{12}")


def _ruta(cid: str) -> str:
    if not _RE_ID.fullmatch(cid or ""):
        raise ValueError("id de chat inválido")
    return os.path.join(CARPETA, f"{cid}.json")


def nuevo() -> dict:
    """Chat en memoria: no se escribe a disco hasta el primer mensaje."""
    ahora = time.time()
    return {"id": uuid.uuid4().hex[:12], "titulo": _titulo_nuevo(),
            "titulo_manual": False, "creado": ahora, "actualizado": ahora,
            "mensajes": []}


def guardar(chat: dict) -> None:
    with _lock:
        os.makedirs(CARPETA, exist_ok=True)
        chat["actualizado"] = time.time()
        chat["mensajes"] = chat["mensajes"][-MAX_MENSAJES:]
        ruta = _ruta(chat["id"])
        tmp = ruta + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(chat, f, ensure_ascii=False)
        os.replace(tmp, ruta)      # escritura atómica: nunca queda a medias


def cargar(cid: str):
    try:
        with open(_ruta(cid), "r", encoding="utf-8") as f:
            chat = json.load(f)
        if not isinstance(chat, dict) or not isinstance(chat.get("mensajes"), list):
            return None
        chat["id"] = cid
        chat.setdefault("titulo", _titulo_nuevo())
        chat.setdefault("titulo_manual", False)
        return chat
    except (OSError, ValueError):
        return None


def listar() -> list[dict]:
    """[{id, titulo, actualizado}] del más reciente al más viejo."""
    if not os.path.isdir(CARPETA):
        return []
    filas = []
    for nombre in os.listdir(CARPETA):
        if not nombre.endswith(".json"):
            continue
        c = cargar(nombre[:-5]) if _RE_ID.fullmatch(nombre[:-5]) else None
        if c:
            filas.append({"id": c["id"], "titulo": c["titulo"],
                          "actualizado": c.get("actualizado", 0)})
    return sorted(filas, key=lambda f: f["actualizado"], reverse=True)


def renombrar(chat: dict, titulo: str) -> None:
    titulo = " ".join((titulo or "").split())[:60]
    if not titulo:
        return
    chat["titulo"] = titulo
    chat["titulo_manual"] = True
    if chat["mensajes"]:
        guardar(chat)


def borrar(cid: str) -> None:
    try:
        os.remove(_ruta(cid))
    except OSError:
        pass


def agregar_intercambio(chat: dict, usuario: str, respuesta: str) -> None:
    chat["mensajes"].append({"role": "user", "content": usuario})
    chat["mensajes"].append({"role": "assistant", "content": respuesta})
    if chat["titulo"] == _titulo_nuevo() and not chat["titulo_manual"]:
        chat["titulo"] = titulo_rapido(usuario)
    guardar(chat)


def titulo_rapido(texto: str) -> str:
    """Título inmediato (sin IA): primeras palabras del primer mensaje."""
    texto = re.sub(r"\[Adjunto:[^\]]*\]\s*", "", texto or "").strip()
    texto = " ".join(texto.split())
    if not texto:
        return _titulo_nuevo()
    return texto[:40].rstrip() + ("…" if len(texto) > 40 else "")


def titulo_con_ia(chat: dict, participantes) -> bool:
    """Pide a una IA un título corto. Devuelve True si cambió el título.
    Se llama en un hilo aparte; si falla, queda el título rápido."""
    if chat["titulo_manual"] or not chat["mensajes"]:
        return False
    primero = chat["mensajes"][0]["content"][:400]
    for nombre, cliente, modelo in participantes[:2]:
        try:
            r = cliente.chat.completions.create(
                model=modelo, max_tokens=40, temperature=0.3,
                messages=[
                    {"role": "system", "content":
                     t("Da un título de 2 a 5 palabras para este chat, en el mismo idioma "
                       "del mensaje. Responde SOLO el título, sin comillas ni punto final.")},
                    {"role": "user", "content": primero},
                ])
            titulo = (r.choices[0].message.content or "").strip().strip("\"'«»“”.").strip()
            titulo = " ".join(titulo.split())[:50]
            if titulo and not chat["titulo_manual"]:
                chat["titulo"] = titulo
                guardar(chat)
                return True
        except Exception:
            continue
    return False
