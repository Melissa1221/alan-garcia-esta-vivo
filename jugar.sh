#!/bin/sh
# Abre el juego en macOS o Linux. La primera vez prepara el entorno (.venv) e instala pygame.
cd "$(dirname "$0")" || exit 1

version_ok() {   # pygame 2.6.1 trae instalador listo para Python 3.12 y 3.13
    "$1" -c 'import sys; sys.exit(not (3, 12) <= sys.version_info[:2] <= (3, 13))' 2>/dev/null
}

if ! version_ok .venv/bin/python || ! .venv/bin/python -c 'import pygame' 2>/dev/null; then
    echo "Preparando el entorno (solo la primera vez)..."
    PY=""
    for p in python3.13 python3.12 python3 python; do
        if command -v "$p" >/dev/null 2>&1 && version_ok "$p"; then PY=$p; break; fi
    done
    if [ -n "$PY" ] && "$PY" -m venv --clear .venv 2>/dev/null; then
        .venv/bin/python -m pip install -q -r requirements.txt || exit 1
    elif command -v uv >/dev/null 2>&1; then          # plan B: uv descarga Python si hace falta
        uv venv -q --clear -p 3.12 .venv && uv pip install -q -p .venv/bin/python -r requirements.txt || exit 1
    else
        echo "Falta Python 3.12 o 3.13: https://www.python.org/downloads/"
        echo "(En Ubuntu/Debian puede faltar el modulo venv: sudo apt install python3-venv)"
        exit 1
    fi
fi
exec .venv/bin/python main.py "$@"
