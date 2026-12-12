@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ================================
echo   VIERNES - Instalacion
echo ================================
echo.

python --version >nul 2>&1
if errorlevel 1 (
  echo No se encontro Python. Instalalo desde https://www.python.org/downloads/
  pause
  exit /b 1
)

echo Instalando dependencias...
python -m pip install -r requirements.txt
if errorlevel 1 (
  echo.
  echo Algo fallo al instalar las dependencias. Revisa el mensaje de arriba.
  echo.
)

echo.
echo Listo. Abre VIERNES con launcher.pyw (doble clic) y pega tu API key en Proveedores
echo o ejecuta: python main.py
echo.
pause
