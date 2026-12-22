@echo off
cd /d "%~dp0"
py -3.12 --version >nul 2>&1
if errorlevel 1 (
 echo Necesitas Python 3.12. Instala con: py install 3.12
 pause
 exit /b 1
)
py -3.12 -c "import streamlit,pandas,plotly,openpyxl" >nul 2>&1
if errorlevel 1 (
 py -3.12 -m pip install --only-binary=:all: -r requirements.txt
 if errorlevel 1 goto error
)
py -3.12 -m streamlit run dashboard_odm.py --server.address 127.0.0.1
if errorlevel 1 goto error
exit /b 0
:error
echo No se pudo iniciar. Revisa el error.
pause
exit /b 1
