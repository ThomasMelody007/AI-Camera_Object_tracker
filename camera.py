"""Camera acquisition; OpenCV devices and network streams."""
from __future__ import annotations

import cv2


def parse_source(value: str):
    value = str(value).strip()
    if value.isdecimal():
        return int(value)
    if value.startswith(("http://", "https://", "rtsp://", "rtmp://")):
        return value
    raise ValueError("Use a webcam number (0, 1, ...) or HTTP(S)/RTSP/RTMP camera URL.")


def open_camera(source: str, width: int, height: int, fps: int):
    parsed = parse_source(source)
    capture = cv2.VideoCapture(parsed, cv2.CAP_DSHOW) if isinstance(parsed, int) and __import__('sys').platform == 'win32' else cv2.VideoCapture(parsed)
    if not capture.isOpened():
        capture.release()
        raise RuntimeError(f"Unable to open camera source: {source}. Check permissions and camera availability.")
    capture.set(cv2.CAP_PROP_FRAME_WIDTH, int(width))
    capture.set(cv2.CAP_PROP_FRAME_HEIGHT, int(height))
    capture.set(cv2.CAP_PROP_FPS, int(fps))
    capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    return capture


def scan_cameras(limit: int = 5) -> list[int]:
    indices = []
    for i in range(limit):
        cap = cv2.VideoCapture(i, cv2.CAP_DSHOW) if __import__('sys').platform == 'win32' else cv2.VideoCapture(i)
        try:
            if cap.isOpened():
                ok, _ = cap.read()
                if ok:
                    indices.append(i)
        finally:
            cap.release()
    return indices
