@echo off
setlocal
cd /d "%~dp0"
title Cliente SEFEL

if not exist ".venv\Scripts\python.exe" (
    echo Primero debe ejecutar Instalar.bat
    pause
    exit /b 1
)

echo ========================================
echo       CONEXION AL SERVIDOR SEFEL
echo ========================================

set /p "SEFEL_HOST=Ingrese la direccion IP del servidor: "

if not defined SEFEL_HOST set "SEFEL_HOST=127.0.0.1"

REM Comprobamos la conexion antes de abrir la aplicacion.

echo.
echo Verificando conexion con el servidor...

".venv\Scripts\python.exe" verificar_servicios.py

if errorlevel 1 (
    echo No se pudo conectar al servidor SEFEL.
    echo Compruebe la direccion IP y la conexion de red.
    pause
    exit /b 1
)

REM Abrimos el cliente sin iniciar otro servidor.

".venv\Scripts\python.exe" app.py

pause
