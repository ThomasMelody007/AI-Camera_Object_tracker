"""Application configuration and persistence."""
from __future__ import annotations
from dataclasses import dataclass, asdict
from pathlib import Path
import json

SETTINGS_PATH = Path.home() / '.ai_camera_tracker' / 'settings.json'


@dataclass
class Settings:
    source: str = '0'
    width: int = 1280
    height: int = 720
    camera_fps: int = 30
    imgsz: int = 416
    confidence: float = 0.35
    model: str = 'yolo26n.pt'
    device: str = 'cpu'
    process_every: int = 1
    flip: str = 'Off'
    rotation: str = '0'
    ai_enabled: bool = True
    face_quality: bool = False
    face_resolution: str = '640'
    face_interval: str = '1'
    face_enabled: bool = False
    face_confidence: float = 0.75
    face_landmarks: bool = False
    face_ids: bool = True
    face_trails: bool = False
    face_focus: int | None = None
    face_privacy: str = 'Normal'
    face_strength: int = 80
    face_padding: int = 30
    heatmap: bool = False
    palette: str = 'Default'
    category: str = 'All'
    labels: bool = True
    box_width: int = 2
    focus_id: int | None = None
    trails: bool = True
    log_events: bool = False

    @classmethod
    def load(cls):
        if not SETTINGS_PATH.is_file():
            return cls()
        try:
            data = json.loads(SETTINGS_PATH.read_text(encoding='utf8'))
            allowed = set(cls.__dataclass_fields__)
            return cls(**{k: v for k, v in data.items() if k in allowed})
        except (OSError, ValueError, TypeError):
            return cls()

    def save(self):
        SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
        SETTINGS_PATH.write_text(json.dumps(asdict(self), indent=2), encoding='utf8')
