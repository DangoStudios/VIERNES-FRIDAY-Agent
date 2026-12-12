"""Sistema de logging y reporte de errores mejorado para FRIDAY.

Proporciona:
- Logging a archivo con timestamps y tracebacks completos
- Reportes de crashes estructurados
- Contexto de sesión para debugging
"""

import json
import os
import traceback
from datetime import datetime
from pathlib import Path


class ErrorInfo:
    """Estructura para información de error capturada."""

    def __init__(self, exception: Exception, context: str = "",
                 traceback_str: str = "", timestamp: str = None):
        self.timestamp = timestamp or datetime.now().isoformat()
        self.exception_type = type(exception).__name__
        self.exception_message = str(exception)[:500]  # Limitar longitud
        self.context = context  # Contexto donde ocurrió el error
        self.traceback = traceback_str or traceback.format_exc()
        self.session_id = os.environ.get("FRIDAY_SESSION_ID", "unknown")

    def to_dict(self) -> dict:
        """Convierte el error a diccionario para serialización."""
        return {
            "timestamp": self.timestamp,
            "exception_type": self.exception_type,
            "exception_message": self.exception_message,
            "context": self.context,
            "traceback": self.traceback,
            "session_id": self.session_id,
        }

    def to_summary(self) -> str:
        """Resumen legible del error."""
        return (
            f"[{self.timestamp}] {self.exception_type}: {self.exception_message}\n"
            f"Contexto: {self.context}\n"
            f"Session: {self.session_id}\n"
            f"Traceback: {self.traceback[:200]}..."
        )


class Logger:
    """Logger que escribe a archivo y mantiene cola en memoria."""

    def __init__(self, log_dir: str = "logs", max_file_size: int = 10 * 1024 * 1024):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.max_file_size = max_file_size
        # RLock: por si una rotación futura vuelve a escribir desde dentro del
        # mismo hilo; con Lock normal eso congelaba la app.
        self._lock = __import__("threading").RLock()
        self._hoy = datetime.now().strftime("%Y-%m-%d")
        self._archivo = self._log_file()
        self._escribir_en_file("=== Nuevo registro de sesión ===\n")

    def _log_file(self) -> Path:
        """Genera nombre de archivo de log por fecha."""
        return self.log_dir / f"friday-{self._hoy}.log"

    def _necesitar_rotacion(self) -> bool:
        """Verifica si necesita rotar el archivo de log."""
        try:
            return self._archivo.stat().st_size > self.max_file_size
        except OSError:
            return False

    def _rotar(self):
        """Rota el archivo de log actual (renombra y empieza uno nuevo)."""
        if not self._necesitar_rotacion():
            return
        # Microsegundos: con solo %H%M%S dos rotaciones en el mismo segundo
        # chocaban, el rename fallaba y se reintentaba en bucle.
        timestamp = datetime.now().strftime("%H%M%S_%f")
        archivo_antiguo = self.log_dir / f"friday-{self._hoy}.log"
        nuevo_nombre = self.log_dir / f"friday-{self._hoy}.log.old.{timestamp}"
        try:
            archivo_antiguo.rename(nuevo_nombre)
        except OSError:
            # Si no se puede renombrar (archivo bloqueado), se sigue usando
            # el actual en vez de entrar en recursión.
            return
        self._archivo = self._log_file()
        try:
            with open(self._archivo, "a", encoding="utf-8") as f:
                f.write("=== Archivo rotado anterior ===\n")
        except OSError:
            pass

    def _escribir_en_file(self, mensaje: str):
        """Escribe un mensaje en el archivo de log."""
        with self._lock:
            try:
                hoy = datetime.now().strftime("%Y-%m-%d")
                if hoy != self._hoy:
                    # La app puede quedar abierta pasada la medianoche.
                    self._hoy = hoy
                    self._archivo = self._log_file()
                if self._necesitar_rotacion():
                    self._rotar()
                with open(self._archivo, "a", encoding="utf-8") as f:
                    f.write(mensaje)
            except Exception:
                # Fallback: intentar imprimir en stderr
                import sys
                print(f"Logging error: {mensaje}", file=sys.stderr)

    def error(self, exception: Exception, context: str = "") -> ErrorInfo:
        """Registra un error con traceback completo."""
        tb_str = traceback.format_exc() if hasattr(traceback, 'format_exc') else "traceback unavailable"
        info = ErrorInfo(exception, context, tb_str)
        self._escribir_en_file(info.to_summary() + "\n")
        return info

    def evento(self, nombre: str, **props) -> None:
        """Registra un evento general."""
        timestamp = datetime.now().isoformat()
        props_str = json.dumps(props, ensure_ascii=False, indent=2)[:500]
        mensaje = f"[{timestamp}] EVENTO: {nombre} | {props_str}\n"
        self._escribir_en_file(mensaje)

    def crasheo(self, exception: Exception, contexto_adicional: str = "") -> str:
        """Genera un reporte de crash listo para compartir."""
        info = self.error(exception, contexto_adicional)
        reporte = f"""
=== CRASH REPORT FRIDAY ===
Timestamp: {info.timestamp}
Exception: {info.exception_type}
Message: {info.exception_message}
Context: {info.context}
Session ID: {info.session_id}

=== TRACEBACK ===
{info.traceback}

=== END REPORT ===
"""
        return reporte


# Logger global singleton
_logger: Logger = None


def obtener_logger() -> Logger:
    """Obtiene o crea el logger global."""
    global _logger
    if _logger is None:
        _logger = Logger()
    return _logger


def inicializar_logging(log_dir: str = "logs") -> Logger:
    """Inicializa el sistema de logging global."""
    global _logger
    _logger = Logger(log_dir)
    return _logger


def registrar_error(exception: Exception, contexto: str = "") -> str:
    """Registra un error y retorna un reporte de crash."""
    logger = obtener_logger()
    return logger.crasheo(exception, contexto)


def log_evento(nombre: str, **props) -> None:
    """Registra un evento en el log."""
    logger = obtener_logger()
    logger.evento(nombre, **props)


# Handler para excepciones no capturadas
def configurar_manejador_errores():
    """Configura manejador para excepciones no capturadas a nivel de proceso."""
    import sys

    def _manejo_excep_hook(tipo, valor, tb):
        logger = obtener_logger()
        reporte = logger.crasheo(valor, "Excepción no capturada (excepthook)")
        # Escribir en stderr para que se vea en la consola
        import traceback as tb_mod
        tb_mod.print_exception(tipo, valor, tb)
        sys.__excepthook__(tipo, valor, tb)

    sys.excepthook = _manejo_excep_hook


# Configurar al importar (opcional - descomentar si se quiere automático)
# configurar_manejador_errores()