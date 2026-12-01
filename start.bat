@echo off
REM auditor-ssdf - de dois cliques para subir tudo (Windows).
REM Exemplos:  start.bat            start.bat -Ollama            start.bat stop
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start.ps1" %*
if errorlevel 1 pause
