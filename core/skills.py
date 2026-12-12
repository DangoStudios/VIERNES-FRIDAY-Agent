import os
import json
from pathlib import Path

from core.config import SKILLS_DIR, SKILLS_USUARIO_DIR
from core.i18n import t, t_fmt

SKILLS_DIR_PATH = Path(SKILLS_DIR)
SKILLS_USUARIO_PATH = Path(SKILLS_USUARIO_DIR)


def _parse_md(ruta: str):
    try:
        with open(ruta, "r", encoding="utf-8") as f:
            texto = f.read()
    except Exception:
        return None

    nombre = os.path.splitext(os.path.basename(ruta))[0]
    descripcion = ""
    cuerpo = texto

    if texto.startswith("---"):
        partes = texto.split("---", 2)
        if len(partes) >= 3:
            meta, cuerpo = partes[1], partes[2].strip()
            for linea in meta.splitlines():
                if ":" in linea:
                    k, v = linea.split(":", 1)
                    k, v = k.strip().lower(), v.strip().strip('"').strip("'")
                    if k == "name":
                        nombre = v
                    elif k in ("description", "descripcion"):
                        descripcion = v

    if not descripcion:
        for linea in cuerpo.splitlines():
            linea = linea.strip()
            if linea and not linea.startswith("#"):
                descripcion = linea[:120]
                break

    return {
        "name": nombre,
        "description": descripcion or f"Skill {nombre}",
        "content": cuerpo.strip(),
        "path": ruta,
    }


def _cargar_skill_desde_directorio(directorio: Path, skills: dict, builtin: bool = False):
    """Carga skills desde un directorio (installed/ o builtin/)."""
    if not directorio.exists():
        return
    for item in sorted(directorio.iterdir()):
        if item.is_dir():
            manifest_path = item / "skill.json"
            main_path = item / "main.py"
            if manifest_path.exists() and main_path.exists():
                try:
                    with open(manifest_path, "r", encoding="utf-8") as f:
                        manifest = json.load(f)
                    with open(main_path, "r", encoding="utf-8") as f:
                        content = f.read()
                    skill_info = {
                        "name": manifest.get("name", item.name),
                        "description": manifest.get("description", f"Skill {item.name}"),
                        "content": content,
                        "path": str(main_path),
                        "tools": manifest.get("tools", []),
                        "permissions": manifest.get("permissions", []),
                    }
                    if builtin:
                        skill_info["_builtin"] = True
                    skills[skill_info["name"]] = skill_info
                except Exception as e:
                    try:
                        from core.logging import log_evento
                        log_evento("skill_load_failed", skill=item.name, error=str(e)[:200])
                    except Exception:
                        pass


def cargar_skills() -> dict:
    skills = {}
    # 1. Skills built-in (incluidas en el exe)
    _cargar_skill_desde_directorio(SKILLS_DIR_PATH / "builtin", skills, builtin=True)
    # 2. Skills instaladas por el usuario
    _cargar_skill_desde_directorio(SKILLS_USUARIO_PATH / "installed", skills, builtin=False)
    # 3. Skills legacy (.md). Se leen del proyecto y de la carpeta escribible:
    #    así las creadas desde Ajustes se ven también en el .exe.
    for base in (SKILLS_DIR_PATH, SKILLS_USUARIO_PATH):
        if not base.is_dir():
            try:
                base.mkdir(parents=True, exist_ok=True)
            except OSError:
                continue
        for archivo in sorted(base.glob("*.md")):
            if archivo.name.startswith("_"):
                continue
            info = _parse_md(str(archivo))
            if info:
                skills[info["name"]] = info
    return skills


def listar_skills(skills: dict) -> str:
    if not skills:
        return t("No hay skills en la carpeta skills/.")
    lineas = [t("Skills disponibles:")]
    for n, s in skills.items():
        lineas.append(f"• {n}: {s.get('description', '')}")
    return "\n".join(lineas)


def texto_skills_para_system(skills: dict) -> str:
    if not skills:
        return ""
    bloques = ["SKILLS (instrucciones especializadas; síguelas cuando apliquen):\n"]
    for n, s in skills.items():
        bloques.append(f"### Skill: {n}\n{s['content']}\n")
    return "\n".join(bloques)


def usar_skill(skills: dict, nombre: str, parametro: str = "") -> str:
    if nombre not in skills:
        return t_fmt("Skill '{}' no encontrada.\n\n{}", nombre, listar_skills(skills))

    skill = skills[nombre]

    # Si la skill tiene un archivo main.py, ejecutarla
    if "path" in skill and skill["path"].endswith("main.py"):
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location(f"skill_{nombre}", skill["path"])
            modulo = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(modulo)

            # Llamar a la función run si existe
            if hasattr(modulo, "run"):
                resultado = modulo.run(parametro)
                return str(resultado)
            else:
                return t_fmt("Skill '{}' no tiene función run().", nombre)
        except Exception as e:
            return t_fmt("Error ejecutando skill '{}': {}", nombre, e)

    # Fallback: skill legacy estilo plantilla (.md)
    plantilla = skill.get("content", "")
    out = plantilla.replace("{{input}}", parametro).replace("{{parametro}}", parametro)
    if parametro and "{{input}}" not in plantilla and "{{parametro}}" not in plantilla:
        out = t_fmt("{}\n\nPedido del usuario: {}", out, parametro)
    return out
