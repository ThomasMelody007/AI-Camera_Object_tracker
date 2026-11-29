"""Resolve immutable packaged models without using the network."""
import sys
from pathlib import Path

def bundled_model(name):
    if not getattr(sys, 'frozen', False):
        return None
    path = Path(sys._MEIPASS) / 'models' / name
    if not path.is_file():
        raise RuntimeError(f'Bundled AI model missing: {name}. Reinstall the application.')
    return path
