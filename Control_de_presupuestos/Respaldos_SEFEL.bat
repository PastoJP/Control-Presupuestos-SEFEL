@echo off
setlocal
cd /d "%~dp0"
title Respaldos SEFEL

if not exist ".venv\Scripts\python.exe" (
    echo Primero debe ejecutar Instalar.bat
    pause
    exit /b 1
)

".venv\Scripts\python.exe" respaldos.py

pause
