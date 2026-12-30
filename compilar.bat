@echo off
chcp 65001 > nul
title Compilar Radio Broadcaster Accesible
cd /d "%~dp0"
echo ========================================================
echo Compilando Radio Broadcaster Accesible a Ejecutable (.exe)
echo ========================================================
python -m PyInstaller --clean RadioBroadcaster.spec
if %ERRORLEVEL% EQU 0 (
    echo.
    echo ========================================================
    echo Compilación exitosa. El ejecutable se encuentra en dist\RadioBroadcasterAccesible\
    echo ========================================================
) else (
    echo.
    echo Ocurrió un error durante la compilación.
)
pause
