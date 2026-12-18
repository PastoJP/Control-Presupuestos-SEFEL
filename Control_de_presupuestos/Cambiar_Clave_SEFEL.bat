@echo off
setlocal
cd /d "%~dp0"
title SEFEL - Cambiar clave
if not exist ".venv\Scripts\python.exe" (
    echo Primero debe ejecutar Instalar.bat
    pause
    exit /b 1
)
".venv\Scripts\python.exe" cambiar_clave.py
pause
