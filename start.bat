@echo off
REM auditor-ssdf - de dois cliques para subir tudo (Windows).
REM Exemplos:  start.bat     start.bat stop     start.bat logs     start.bat help
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start.ps1" %*
if errorlevel 1 (
  echo.
  echo Algo deu errado. Leia a mensagem acima.
  pause
)
