@echo off
setlocal
cd /d "%~dp0"
py --version >nul 2>&1
if errorlevel 1 (
 python instalador.py
) else (
 py instalador.py
)
if errorlevel 1 pause
