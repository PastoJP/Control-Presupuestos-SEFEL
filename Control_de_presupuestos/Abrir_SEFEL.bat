@echo off
setlocal
cd /d "%~dp0"
title Servidor y aplicacion SEFEL

if not exist ".venv\Scripts\python.exe" (
    echo Primero debe ejecutar Instalar.bat
    pause
    exit /b 1
)

echo ========================================
echo       SERVIDOR CENTRAL SEFEL
echo ========================================

ipconfig

echo.
set /p "IP_SERVIDOR=Ingrese la direccion IPv4 del servidor: "

REM Si no se ingresa una IP, utilizamos el modo local.

if not defined IP_SERVIDOR set "IP_SERVIDOR=127.0.0.1"

set "SEFEL_HOSTS=127.0.0.1,localhost,%IP_SERVIDOR%"
set "SEFEL_HOST=127.0.0.1"

REM Iniciamos los servicios Django.

start "Servidor SEFEL" ".venv\Scripts\python.exe" iniciar_servidor.py

REM Esperamos hasta que los servicios respondan.

echo.
echo Comprobando disponibilidad del servidor...

".venv\Scripts\python.exe" verificar_servicios.py

if errorlevel 1 (
    echo No fue posible conectar con todos los servicios.
    pause
    exit /b 1
)

REM Abrimos la aplicacion solamente si el servidor responde.

".venv\Scripts\python.exe" app.py

pause
