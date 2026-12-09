#!/usr/bin/env bash
# Arranca el Automatizador de facturas para pymes con su interfaz web:
#   ./iniciar.sh   ->  http://127.0.0.1:8101/
# Crea .venv si no existe, instala dependencias, copia .env.example
# a .env si no existe, regenera los ejemplos e ingiere el CSV de
# ejemplo en una base de demo (facturas_demo.db, no toca facturas.db).
set -e
cd "$(dirname "$0")"

if ! command -v python3 >/dev/null 2>&1; then
  echo "No se encontro python3. Instala Python 3.12 o superior."
  exit 1
fi

if [ ! -d .venv ]; then
  echo "Creando entorno virtual..."
  python3 -m venv .venv
fi
if [ ! -f .env ]; then
  echo "Copiando .env.example a .env..."
  cp .env.example .env
fi
echo "Instalando dependencias..."
.venv/bin/pip install -q -e ".[dev]"
echo "Regenerando ficheros de ejemplo..."
.venv/bin/python scripts/generar_ejemplos.py
echo "Ingiriendo ejemplos en la base de demo..."
export FACTURAS_DATABASE_URL="sqlite:///./facturas_demo.db"
.venv/bin/facturas --db "sqlite:///./facturas_demo.db" ingestar examples/facturas_ejemplo.csv
echo
echo "Arrancando el servidor en http://127.0.0.1:8101/ ..."
.venv/bin/facturas servir --puerto 8101 &
SERVIDOR_PID=$!
sleep 3
if command -v xdg-open >/dev/null 2>&1; then
  xdg-open http://127.0.0.1:8101/ >/dev/null 2>&1 &
elif command -v open >/dev/null 2>&1; then
  open http://127.0.0.1:8101/ &
fi
echo "Servidor en marcha (PID $SERVIDOR_PID). Pulsa Ctrl+C para pararlo."
wait "$SERVIDOR_PID"
