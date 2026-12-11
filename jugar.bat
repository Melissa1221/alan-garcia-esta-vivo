@echo off
rem Abre el juego en Windows. La primera vez prepara el entorno (.venv) e instala pygame.
cd /d "%~dp0"

if exist .venv\Scripts\python.exe (
    .venv\Scripts\python.exe -c "import sys, pygame; sys.exit(not (3, 12) <= sys.version_info[:2] <= (3, 13))" 2>nul && goto jugar
)

echo Preparando el entorno, solo la primera vez...
rem pygame 2.6.1 trae instalador listo para Python 3.12 y 3.13
py -3.13 -m venv --clear .venv 2>nul || py -3.12 -m venv --clear .venv 2>nul || python -m venv --clear .venv 2>nul
.venv\Scripts\python.exe -c "import sys; sys.exit(not (3, 12) <= sys.version_info[:2] <= (3, 13))" 2>nul
if errorlevel 1 (
    echo Falta Python 3.12 o 3.13: https://www.python.org/downloads/
    pause
    exit /b 1
)
.venv\Scripts\python.exe -m pip install -q -r requirements.txt
if errorlevel 1 (
    pause
    exit /b 1
)

:jugar
.venv\Scripts\python.exe main.py %*
