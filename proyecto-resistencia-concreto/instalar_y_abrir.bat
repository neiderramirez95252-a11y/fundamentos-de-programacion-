@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === Resistencia del concreto a los 7 y 28 dias ===
if not exist .venv (
  echo Creando el entorno virtual .venv ...
  python -m venv .venv
)
call .venv\Scripts\activate.bat
echo Instalando librerias (solo tarda la primera vez)...
python -m pip install -q -r requirements.txt
echo.
echo Abriendo la pagina en el navegador. Para detenerla cierra esta ventana.
streamlit run main.py
pause
