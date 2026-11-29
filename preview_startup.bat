@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" startup_animation.py
) else (
    py -3.12 -m venv .previewvenv
    if errorlevel 1 goto failed
    ".previewvenv\Scripts\python.exe" -m pip install PySide6
    if errorlevel 1 goto failed
    ".previewvenv\Scripts\python.exe" startup_animation.py
)
if errorlevel 1 goto failed
exit /b 0
:failed
echo Preview failed. Check Python 3.12 and PySide6.
pause
exit /b 1
