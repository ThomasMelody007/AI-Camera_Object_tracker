@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo [ARGUS VISION] Environment missing. Run install.bat first.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" main.py
if errorlevel 1 (
    echo.
    echo [ARGUS VISION] Application stopped with an error.
    pause
)
endlocal
