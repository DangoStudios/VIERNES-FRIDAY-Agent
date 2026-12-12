"""Gestor de skills remotas para FRIDAY.
Permite instalar, listar y remover skills desde un catálogo remoto.
"""

import json
import hashlib
import os
import tempfile
import shutil
import urllib.request
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Any

from core.config import CFG, SKILLS_DIR, SKILLS_USUARIO_DIR
from core.i18n import t, t_fmt
from core.logging import log_evento

SKILLS_DIR_PATH = Path(SKILLS_DIR)

# Catálogo remoto opcional. Se puede configurar en config.json
# ("catalogo_skills": "https://.../index.json") o con la variable de entorno
# FRIDAY_SKILL_CATALOG. Sin URL, /skill list solo muestra las instaladas.
def _catalog_url() -> str:
    return (str(CFG.get("catalogo_skills") or "")
            or os.environ.get("FRIDAY_SKILL_CATALOG", "")).strip()

# Directorio de skills instaladas por el usuario (siempre escribible, también
# con la app empaquetada donde _MEIPASS es de solo lectura).
INSTALLED_DIR = Path(SKILLS_USUARIO_DIR) / "installed"
# Directorio de skills built-in (incluidas en el exe)
BUILTIN_DIR = SKILLS_DIR_PATH / "builtin"
try:
    INSTALLED_DIR.mkdir(parents=True, exist_ok=True)
except OSError:
    pass


class SecurityError(Exception):
    """La descarga no coincide con el hash esperado del catálogo."""


class SkillManager:
    """Gestiona la instalación y carga de skills."""

    def __init__(self):
        self._cache: Optional[Dict] = None

    def _descargar_catalogo(self) -> Dict:
        """Descarga el índice de skills disponibles."""
        if self._cache is not None:
            return self._cache
        url = _catalog_url()
        if not url:
            self._cache = {}
            return self._cache
        try:
            with urllib.request.urlopen(url, timeout=10) as r:
                datos = json.load(r)
            # El catálogo debe ser un objeto {nombre: info}; si el servidor
            # devuelve otra cosa (lista, null...) no se rompe /skill list.
            self._cache = datos if isinstance(datos, dict) else {}
            return self._cache
        except Exception as e:
            log_evento("skill_catalog_download_failed", error=str(e))
            self._cache = {}
            return self._cache

    def listar_disponibles(self) -> Dict[str, Dict]:
        """Devuelve skills disponibles en el catálogo remoto."""
        catalogo = self._descargar_catalogo()
        # Filtrar solo las que tienen versión y URL
        return {k: v for k, v in catalogo.items()
                if isinstance(v, dict) and "version" in v and "zip_url" in v}

    def listar_instaladas(self) -> Dict[str, Dict]:
        """Devuelve skills instaladas localmente."""
        skills = {}
        for item in (INSTALLED_DIR.iterdir() if INSTALLED_DIR.is_dir() else []):
            if item.is_dir():
                manifest_path = item / "skill.json"
                if manifest_path.exists():
                    try:
                        with open(manifest_path, "r", encoding="utf-8") as f:
                            skills[item.name] = json.load(f)
                    except Exception:
                        pass
        # También incluir built-in
        for item in (BUILTIN_DIR.iterdir() if BUILTIN_DIR.is_dir() else []):
            if item.is_dir():
                manifest_path = item / "skill.json"
                if manifest_path.exists():
                    try:
                        with open(manifest_path, "r", encoding="utf-8") as f:
                            data = json.load(f)
                            data["_builtin"] = True
                            skills[item.name] = data
                    except Exception:
                        pass
        return skills

    def instalar(self, nombre: str) -> bool:
        """Instala una skill desde el catálogo remoto."""
        if not _catalog_url():
            raise ValueError(t("No hay catálogo de skills configurado. "
                               "Añade «catalogo_skills» en config.json."))
        catalogo = self._descargar_catalogo()
        if nombre not in catalogo:
            raise ValueError(t_fmt("Skill '{}' no encontrada en el catálogo.", nombre))

        skill_info = catalogo[nombre]
        if not isinstance(skill_info, dict):
            raise ValueError(t_fmt("La entrada '{}' del catálogo no es válida.", nombre))
        version = skill_info.get("version", "1.0.0")
        zip_url = skill_info.get("zip_url")
        expected_sha256 = skill_info.get("sha256")

        if not zip_url:
            raise ValueError(t_fmt("Skill '{}' no tiene URL de descarga.", nombre))

        # Descargar ZIP a archivo temporal
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir) / f"{nombre}.zip"
            try:
                urllib.request.urlretrieve(zip_url, tmp_path)
            except Exception as e:
                raise RuntimeError(t_fmt("Error descargando skill: {}", e))

            # Verificar hash SHA-256
            if expected_sha256:
                actual = hashlib.sha256(tmp_path.read_bytes()).hexdigest()
                if actual != expected_sha256:
                    raise SecurityError(
                        t_fmt("Hash mismatch para '{}': esperado {}, obtenido {}",
                              nombre, expected_sha256[:16], actual[:16]))

            # Extraer a directorio temporal
            extract_dir = Path(tmpdir) / "extract"
            shutil.unpack_archive(tmp_path, extract_dir)

            # Buscar skill.json (puede estar en subdirectorio si el zip tiene estructura)
            manifest_path = extract_dir / "skill.json"
            if not manifest_path.exists():
                # Buscar en subdirectorios
                for subdir in extract_dir.iterdir():
                    if subdir.is_dir():
                        cand = subdir / "skill.json"
                        if cand.exists():
                            manifest_path = cand
                            extract_dir = subdir  # Usar el subdirectorio como raíz
                            break

            if not manifest_path.exists():
                raise ValueError(t_fmt("Skill '{}' inválida: falta skill.json", nombre))

            with open(manifest_path, "r", encoding="utf-8") as f:
                manifest = json.load(f)

            if manifest.get("name") != nombre:
                raise ValueError(t_fmt("Nombre en skill.json no coincide: {}", manifest.get("name")))

            # Instalar dependencias si hay requirements.txt
            req_path = extract_dir / "requirements.txt"
            if req_path.exists():
                try:
                    subprocess.run(
                        [sys.executable, "-m", "pip", "install", "-r", str(req_path)],
                        check=True, capture_output=True, timeout=120
                    )
                except subprocess.CalledProcessError as e:
                    raise RuntimeError(t_fmt("Error instalando dependencias: {}", e.stderr.decode()))

            # Mover a directorio de instaladas
            dest = INSTALLED_DIR / nombre
            shutil.rmtree(dest, ignore_errors=True)
            shutil.move(str(extract_dir), str(dest))

        log_evento("skill_installed", skill=nombre, version=version)
        return True

    def remover(self, nombre: str) -> bool:
        """Remueve una skill instalada."""
        # No permitir remover built-in
        builtin_path = BUILTIN_DIR / nombre
        if builtin_path.exists():
            raise ValueError(t_fmt("No se puede remover skill built-in '{}'.", nombre))

        dest = INSTALLED_DIR / nombre
        if not dest.exists():
            raise ValueError(t_fmt("Skill '{}' no está instalada.", nombre))

        shutil.rmtree(dest)
        log_evento("skill_removed", skill=nombre)
        return True

    def obtener_skill(self, nombre: str) -> Optional[Dict]:
        """Obtiene info de una skill instalada."""
        instaladas = self.listar_instaladas()
        return instaladas.get(nombre)


# Instancia global
_skill_mgr: Optional[SkillManager] = None


def obtener_skill_mgr() -> SkillManager:
    global _skill_mgr
    if _skill_mgr is None:
        _skill_mgr = SkillManager()
    return _skill_mgr


def instalar_skill(nombre: str) -> str:
    """Comando /skill install <nombre>"""
    mgr = obtener_skill_mgr()
    try:
        mgr.instalar(nombre)
        # Recargar skills en el motor
        from core.skills import cargar_skills
        import core.agent
        core.agent.SKILLS = cargar_skills()
        return t_fmt("✓ Skill '{}' instalada y recargada.", nombre)
    except Exception as e:
        log_evento("skill_install_failed", skill=nombre, error=str(e))
        return t_fmt("✗ Error instalando '{}': {}", nombre, e)


def remover_skill(nombre: str) -> str:
    """Comando /skill remove <nombre>"""
    mgr = obtener_skill_mgr()
    try:
        mgr.remover(nombre)
        from core.skills import cargar_skills
        import core.agent
        core.agent.SKILLS = cargar_skills()
        return t_fmt("✓ Skill '{}' removida.", nombre)
    except Exception as e:
        log_evento("skill_remove_failed", skill=nombre, error=str(e))
        return t_fmt("✗ Error removiendo '{}': {}", nombre, e)


def listar_skills() -> str:
    """Comando /skill list"""
    mgr = obtener_skill_mgr()
    instaladas = mgr.listar_instaladas()
    disponibles = mgr.listar_disponibles()

    lineas = [t("📋 Skills instaladas:")]
    if instaladas:
        for n, info in sorted(instaladas.items()):
            ver = info.get("version", "?")
            src = " (built-in)" if info.get("_builtin") else ""
            lineas.append(f"  • {n} v{ver}{src}")
    else:
        lineas.append(t("  (ninguna)"))

    lineas.append("")
    lineas.append(t("📦 Skills disponibles para instalar:"))
    for n, info in sorted(disponibles.items()):
        if n not in instaladas:
            desc = info.get("description", "")
            lineas.append(f"  • {n} v{info.get('version','?')} — {desc}")

    return "\n".join(lineas)


def procesar_comando_skill(args: str) -> str:
    """Procesa /skill install|list|remove <nombre>"""
    partes = args.strip().split()
    if not partes:
        return t("Uso: /skill install|list|remove <nombre>")

    sub = partes[0].lower()
    if sub == "install":
        if len(partes) < 2:
            return t("Uso: /skill install <nombre>")
        return instalar_skill(partes[1])
    elif sub == "remove" or sub == "uninstall":
        if len(partes) < 2:
            return t("Uso: /skill remove <nombre>")
        return remover_skill(partes[1])
    elif sub == "list" or sub == "ls":
        return listar_skills()
    else:
        return t_fmt("Subcomando '{}' desconocido. Usa: install, list, remove", sub)