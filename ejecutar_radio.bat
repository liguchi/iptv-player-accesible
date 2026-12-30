@echo off
chcp 65001 > nul
title Radio Broadcaster Accesible
cd /d "%~dp0"
echo Iniciando Radio Broadcaster Accesible...
python "%~dp0ejecutar_radio.py"
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo Ocurrió un error al ejecutar el programa.
    pause
)
