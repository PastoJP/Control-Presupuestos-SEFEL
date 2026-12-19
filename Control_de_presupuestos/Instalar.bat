@echo off
setlocal DisableDelayedExpansion
rem SEFEL 3.1.6: entrada al asistente grafico con Python oficial.
rem No requiere administrador, no cambia la seguridad de Windows.
pushd "%~dp0" || goto :carpeta_error
if not exist "inicio_sefel.py" goto :archivos_error
if not exist "instalador.py" goto :archivos_error
rem Preferimos el lanzador oficial de Python registrado en Windows.
where py.exe >nul 2>&1
if errorlevel 1 goto :python_directo
py -3 "inicio_sefel.py"
goto :resultado

:python_directo
rem Alternativa para instalaciones oficiales que incluyen python.exe en PATH.
where python.exe >nul 2>&1
if errorlevel 1 goto :python_error
python "inicio_sefel.py"

:resultado
set "SEFEL_RESULTADO=%ERRORLEVEL%"
popd
if "%SEFEL_RESULTADO%"=="0" exit /b 0
echo.
echo SEFEL termino sin completar la operacion. Si hubo un error,
echo revise instalacion.log y las alertas de seguridad.
pause
exit /b %SEFEL_RESULTADO%

:archivos_error
echo Extraiga todo el ZIP en una carpeta nueva. Faltan archivos de SEFEL.
popd
pause
exit /b 1

:python_error
echo Se requiere Python oficial de 64 bits, version 3.12, 3.13 o 3.14.
echo Instalelo desde https://www.python.org/downloads/windows/
popd
pause
exit /b 1

:carpeta_error
echo No se pudo abrir la carpeta de SEFEL.
pause
exit /b 1
