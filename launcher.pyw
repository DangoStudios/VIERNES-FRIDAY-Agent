"""Doble clic para abrir VIERNES sin ventana de CMD."""
import subprocess
import sys
from pathlib import Path

base = Path(__file__).resolve().parent
main = base / "main.py"
flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
subprocess.Popen([sys.executable, str(main)], cwd=str(base), creationflags=flags)
