@echo off
setlocal
cd /d "%~dp0"
title Instalacion SEFEL

echo ========================================
echo     INSTALACION DEL SISTEMA SEFEL
echo ========================================

REM Comprobamos que Python este instalado.

py --version >nul 2>&1
if errorlevel 1 (
    set "PYTHON=python"
) else (
    set "PYTHON=py"
)
%PYTHON% --version >nul 2>&1

if errorlevel 1 (
    echo ERROR: Python no esta instalado.
    pause
    exit /b 1
)

REM Creamos un entorno virtual independiente.

if not exist ".venv\Scripts\python.exe" (
    %PYTHON% -m venv .venv
    if errorlevel 1 goto error
)

REM Instalamos las dependencias del proyecto.

".venv\Scripts\python.exe" -m pip install -r requirements.txt

if errorlevel 1 goto error

echo.
echo Instalacion completada correctamente.
pause
exit /b 0

:error
echo.
echo ERROR: No se pudo completar la instalacion.
pause
exit /b 1
