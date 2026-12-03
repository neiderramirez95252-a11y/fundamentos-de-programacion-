#!/bin/bash
cd "$(dirname "$0")"
echo "=== Resistencia del concreto a los 7 y 28 días ==="
if [ ! -d .venv ]; then
  echo "Creando el entorno virtual .venv ..."
  python3 -m venv .venv
fi
source .venv/bin/activate
echo "Instalando librerías (solo tarda la primera vez)..."
python -m pip install -q -r requirements.txt
echo
echo "Abriendo la página en el navegador. Para detenerla cierra esta ventana."
streamlit run main.py
