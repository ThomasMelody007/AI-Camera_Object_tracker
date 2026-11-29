"""Lazy loading YOLO and persistent ByteTrack inference."""
from __future__ import annotations


class Detector:
    def __init__(self, model_path='yolo26n.pt', device='cpu'):
        from ultralytics import YOLO
        from bundled_models import bundled_model
        packaged = bundled_model('yolo26n.pt') if model_path == 'yolo26n.pt' else None
        self.model = YOLO(str(packaged) if packaged else model_path)
        self.device = device
        self.names = self.model.names

    def track(self, frame, confidence: float, imgsz: int):
        result = self.model.track(
            frame, persist=True, tracker='bytetrack.yaml', conf=confidence,
            imgsz=imgsz, device=self.device, verbose=False,
        )[0]
        objects = []
        if result.boxes is None or result.boxes.id is None:
            return objects
        coords = result.boxes.xyxy.int().cpu().tolist()
        ids = result.boxes.id.int().cpu().tolist()
        classes = result.boxes.cls.int().cpu().tolist()
        confidences = result.boxes.conf.cpu().tolist()
        for xyxy, tid, cls, conf in zip(coords, ids, classes, confidences):
            objects.append({
                'id': tid, 'class': str(self.names[cls]), 'confidence': float(conf),
                'bbox': tuple(xyxy),
            })
        return objects
