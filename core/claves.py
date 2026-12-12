"""Almacén de API keys.

Usa el Administrador de credenciales de Windows (vía `keyring`): cifrado con
DPAPI, ligado a la cuenta de Windows del usuario. Nunca se escribe una key en
texto plano en disco. Si el almacén no está disponible, la key vive solo en
memoria durante la sesión (y la UI avisa de que no quedó guardada).
"""
SERVICIO = "FRIDAY"

_memoria: dict[str, str] = {}   # respaldo solo-sesión
_persistente = True


def _cuenta(prov_id: str) -> str:
    return f"api:{prov_id}"


def guardar(prov_id: str, clave: str) -> bool:
    """Devuelve True si quedó guardada de forma persistente y segura."""
    global _persistente
    clave = (clave or "").strip()
    if not clave:
        return borrar(prov_id)
    _memoria[prov_id] = clave
    try:
        import keyring
        keyring.set_password(SERVICIO, _cuenta(prov_id), clave)
        return True
    except Exception:
        _persistente = False
        return False


def obtener(prov_id: str) -> str:
    if prov_id in _memoria:
        return _memoria[prov_id]
    try:
        import keyring
        valor = keyring.get_password(SERVICIO, _cuenta(prov_id)) or ""
    except Exception:
        valor = ""
    if valor:
        _memoria[prov_id] = valor
    return valor


def hay(prov_id: str) -> bool:
    return bool(obtener(prov_id))


def borrar(prov_id: str) -> bool:
    _memoria.pop(prov_id, None)
    try:
        import keyring
        keyring.delete_password(SERVICIO, _cuenta(prov_id))
    except Exception:
        pass
    return True


def persistente() -> bool:
    return _persistente


def enmascarar(texto: str, *claves: str) -> str:
    """Quita cualquier key de un texto antes de mostrarlo o registrarlo."""
    for c in claves:
        if c and len(c) >= 6:
            texto = texto.replace(c, "***")
    return texto
