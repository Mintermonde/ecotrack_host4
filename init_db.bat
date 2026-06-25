@echo off
chcp 65001 >nul
echo ========================================
echo  EcoTrack - Inicializacija bazy dannyh
echo ========================================

cd /d %~dp0

set PYTHON="%APPDATA%\kimi-desktop\daimon-share\daimon\runtime\python\.venv\Scripts\python.exe"

%PYTHON% init_db.py

echo.
echo ========================================
echo  Baza dannyh gotova!
echo ========================================
pause