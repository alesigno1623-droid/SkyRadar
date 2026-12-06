@echo off
setlocal
cd /d "%~dp0"
set "INPUT=%~dp0..\Nencini_import"
for %%I in ("%INPUT%") do set "INPUT=%%~fI"
for %%C in (sci scarponi sci_alpinismo scarponi_alpinismo kit) do if not exist "%INPUT%\%%C" mkdir "%INPUT%\%%C"
echo Cartella delle pagine: %INPUT%
start "" explorer "%INPUT%"
echo Salva le pagine HTML complete nelle sottocartelle giuste, poi premi un tasto.
pause
python --version
if errorlevel 1 goto errore
python -m pip install beautifulsoup4
if errorlevel 1 goto errore
python importa_nencini.py "%INPUT%" --italy
if errorlevel 1 goto errore
pause
exit /b 0
:errore
echo Errore: copia il messaggio qui sopra. Nessun aggiornamento GitHub automatico.
pause
exit /b 1
