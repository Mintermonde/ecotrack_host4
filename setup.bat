@echo off
chcp 65001 >nul
echo ========================================
echo  EcoTrack - Ustanovka zavisimostej
echo ========================================

cd /d %~dp0

set PYTHON="%APPDATA%\kimi-desktop\daimon-share\daimon\runtime\python\.venv\Scripts\python.exe"

:: Proverjaem nalichie pip
%PYTHON% -m pip --version >nul 2>&1
if errorlevel 1 (
    echo Pip ne najden. Ustanavlivaju...
    %PYTHON% -m ensurepip --upgrade
    %PYTHON% -m pip install --upgrade pip setuptools wheel
)

%PYTHON% -m pip install -r requirements.txt

echo.
echo ========================================
echo  Ustanovka zavisimostej zavershena!
echo ========================================
pause