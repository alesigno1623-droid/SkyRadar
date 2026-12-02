@echo off
cd /d "%~dp0"
setlocal
where py >nul 2>nul
if errorlevel 1 goto python
py -3.12 --version >nul 2>nul
if errorlevel 1 goto python
set "PY=py -3.12"
goto install
:python
set "PY=python"
:install
%PY% --version || goto error
if not exist .venv\Scripts\python.exe %PY% -m venv .venv || goto error
.venv\Scripts\python.exe -m pip install -r requirements.txt || goto error
.venv\Scripts\python.exe -m playwright install chromium || goto error
.venv\Scripts\python.exe collector.py || goto error
start "" "%~dp0index.html"
echo Controlla lo stato delle fonti nel sito.
pause
exit /b 0
:error
echo Errore: copia il messaggio qui sopra. Consigliato Python 3.12.
pause
exit /b 1
