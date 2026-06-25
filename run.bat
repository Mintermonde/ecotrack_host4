@echo off
chcp 65001 >nul
echo ========================================
echo  EcoTrack - Zapusk servera
echo ========================================
echo.
echo  Otkrojte brauzer: http://localhost:5000
echo  Dlja ostanovki nazhmite Ctrl + C
echo ========================================
echo.

cd /d %~dp0

set PYTHON="%APPDATA%\kimi-desktop\daimon-share\daimon\runtime\python\.venv\Scripts\python.exe"

%PYTHON% app.py

echo.
echo Server ostanovlen
pause