@echo off
setlocal
cd /d "%~dp0"
title SEFEL - Pruebas de regresion
if not exist ".venv\Scripts\python.exe" (
    echo Primero debe ejecutar Instalar.bat
    pause
    exit /b 1
)
echo Las pruebas utilizan copias temporales. No modifican servidor.db.
".venv\Scripts\python.exe" -m unittest probar_detalles probar_estabilidad probar_actualizacion probar_validaciones probar_api probar_final probar_interfaz_312 -v
set "RESULTADO=%ERRORLEVEL%"
if "%RESULTADO%"=="0" (
    echo Pruebas finalizadas. Compruebe el resumen OK y las posibles pruebas omitidas.
) else (
    echo Se detectaron errores. Revise el resultado anterior.
)
pause
exit /b %RESULTADO%
