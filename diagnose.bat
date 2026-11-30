@echo off
cd /d "%~dp0"
echo ==== ARGUS VISION WINDOWS ENVIRONMENT DIAGNOSTICS ====
where py
where python
where git
py -0p
python --version
python -m pip --version
git --version
git config --get user.name
git config --get user.email
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -c "import importlib.util; print({n:bool(importlib.util.find_spec(n)) for n in ['cv2','ultralytics','numpy','PySide6']})"
) else (
    echo No project virtual environment installed yet.
)
echo ==== END ====
pause
