@echo off
setlocal
cd /d "%~dp0"
echo [ARGUS VISION] Checking Python 3.11 or 3.12...
py -3.12 --version >nul 2>&1
if not errorlevel 1 (set "PY=py -3.12" & goto makevenv)
py -3.11 --version >nul 2>&1
if not errorlevel 1 (set "PY=py -3.11" & goto makevenv)
echo Python 3.11 or 3.12 not found. Install Python 3.12 from python.org.
pause
exit /b 1
:makevenv
if not exist ".venv\Scripts\python.exe" (
    %PY% -m venv ".venv"
    if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
echo.
echo [ARGUS VISION] Installed. Run start.bat.
echo First startup will download the YOLO model from Ultralytics.
pause
exit /b 0
:failed
echo [ARGUS VISION] Installation failed. See messages above.
pause
exit /b 1
