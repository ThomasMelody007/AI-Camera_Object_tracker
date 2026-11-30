@echo off
setlocal
cd /d "%~dp0"
py -3.12 -m venv .buildvenv
if errorlevel 1 exit /b 1
set "PY=.buildvenv\Scripts\python.exe"
"%PY%" -m pip install --upgrade pip
if errorlevel 1 exit /b 1
"%PY%" -m pip install torch==2.9.1 torchvision==0.24.1 --index-url https://download.pytorch.org/whl/cpu
if errorlevel 1 exit /b 1
"%PY%" -m pip install -r requirements.txt "pyinstaller>=6.11,<7" "pillow>=10"
if errorlevel 1 exit /b 1
"%PY%" prepare_models.py
if errorlevel 1 exit /b 1
"%PY%" packaging_icon.py
if errorlevel 1 exit /b 1
"%PY%" -m PyInstaller --noconfirm --clean --onedir --windowed --name "ARGUS Vision" --icon app.ico --add-data "models;models" --add-data "assets/argus_logo.png;assets" --collect-all ultralytics --collect-all lap --hidden-import multicam --hidden-import torch --collect-all torchvision --collect-binaries torch --additional-hooks-dir packaging_hooks main.py
if errorlevel 1 exit /b 1
echo Build complete: dist\ARGUS Vision
