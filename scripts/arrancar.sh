#!/bin/bash
# Arranca el gráfico en el Mac. Ejecutar desde la carpeta del proyecto:
#   bash scripts/arrancar.sh

set -euo pipefail
cd "$(dirname "$0")/.."

if [ ! -d .venv ]; then
  python3 -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
pip install -e ".[dev]" >/dev/null

if [ ! -f data/market.sqlite ]; then
  echo "No hay velas guardadas todavía. Se descargan ahora. Puede tardar."
  python scripts/descargar_historico.py
fi

echo "Abre el navegador en http://127.0.0.1:8000"
PYTHONPATH=src python -m app.main
