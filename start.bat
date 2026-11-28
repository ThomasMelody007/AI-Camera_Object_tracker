@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo [AI CAMERA] Environment missing. Run install.bat first.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" main.py
if errorlevel 1 (
    echo.
    echo [AI CAMERA] Application stopped with an error.
    pause
)
endlocal
