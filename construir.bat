@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ================================
echo   FRIDAY - Construir instalador
echo ================================
echo.

python --version >nul 2>&1
if errorlevel 1 goto sinpython

if not exist .venv-build python -m venv .venv-build
call .venv-build\Scripts\activate.bat

echo [1/3] Instalando dependencias...
python -m pip install --upgrade pip >nul
pip install -r requirements.txt -r requirements-build.txt
if errorlevel 1 goto fallo

echo.
echo [2/3] Creando FRIDAY.exe (tarda varios minutos, cierra otros programas)...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
pyinstaller --noconfirm --windowed --name FRIDAY --collect-all customtkinter --collect-all tkinterdnd2 --collect-all ddgs --collect-all plyer --collect-all mcp --hidden-import keyring.backends.Windows --hidden-import httpx --hidden-import httpx2 --add-data "skills;skills" main.py
if errorlevel 1 goto fallo

echo.
echo [3/3] Creando el instalador...
set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ISCC%" goto compilar
set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if exist "%ISCC%" goto compilar
goto sininno

:compilar
"%ISCC%" /DAppVersion=0.1.0 installer\friday.iss
if errorlevel 1 goto fallo
echo.
echo ================================
echo   LISTO. Tu instalador esta en:
echo   installer\Output\FRIDAY-Setup-0.1.0.exe
echo ================================
echo.
echo Huella SHA-256 (para publicarla en tu web):
certutil -hashfile installer\Output\FRIDAY-Setup-0.1.0.exe SHA256
echo.
pause
exit /b 0

:sininno
echo.
echo FRIDAY.exe ya esta en dist\FRIDAY\ (funciona, pero no es instalador).
echo Para crear el instalador, instala Inno Setup 6 (gratis):
echo   https://jrsoftware.org/isdl.php
echo y vuelve a ejecutar este archivo.
pause
exit /b 0

:sinpython
echo No se encontro Python. Instalalo desde https://www.python.org/downloads/
echo (marca "Add python.exe to PATH").
pause
exit /b 1

:fallo
echo.
echo Algo fallo. Copia el mensaje de error de arriba y pasaselo a Claude.
pause
exit /b 1
