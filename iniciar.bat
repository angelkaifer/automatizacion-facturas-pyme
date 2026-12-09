@echo off
REM Arranca el Automatizador de facturas para pymes con su interfaz web.
REM Doble clic y se abre el navegador en http://127.0.0.1:8101/
REM Crea .venv si no existe, instala dependencias, copia .env.example
REM a .env si no existe, regenera los ejemplos e ingiere el CSV de
REM ejemplo en una base de demo (facturas_demo.db, no toca facturas.db).
setlocal
cd /d %~dp0

REM Localiza Python: prueba "python" y si falla usa "py".
where python >nul 2>nul
if %errorlevel% equ 0 goto :python_ok
where py >nul 2>nul
if %errorlevel% equ 0 goto :py_ok
echo No se encontro Python. Instala Python 3.12 o superior y vuelve a intentarlo.
pause
exit /b 1
:py_ok
set "PY=py"
goto :python_listo
:python_ok
set "PY=python"
:python_listo

if not exist .venv (
  echo Creando entorno virtual...
  %PY% -m venv .venv || (echo No se pudo crear el entorno virtual. & pause & exit /b 1)
)
if not exist .env (
  echo Copiando .env.example a .env...
  copy /y .env.example .env >nul
)
echo Instalando dependencias...
.venv\Scripts\python.exe -m pip install -q -e ".[dev]" || (echo Fallo la instalacion. & pause & exit /b 1)
echo Regenerando ficheros de ejemplo...
.venv\Scripts\python.exe scripts\generar_ejemplos.py || (echo Fallo la regeneracion de ejemplos. & pause & exit /b 1)
echo Ingiriendo ejemplos en la base de demo...
set "FACTURAS_DATABASE_URL=sqlite:///./facturas_demo.db"
.venv\Scripts\facturas.exe --db sqlite:///./facturas_demo.db ingestar examples\facturas_ejemplo.csv
echo.
echo Arrancando el servidor en http://127.0.0.1:8101/ ...
start "Facturas PYME" /min .venv\Scripts\facturas.exe servir --puerto 8101
timeout /t 4 /nobreak >nul
start http://127.0.0.1:8101/
echo Servidor en marcha. La interfaz esta en el navegador.
echo Para pararlo, cierra la ventana "Facturas PYME" y esta ventana.
pause
