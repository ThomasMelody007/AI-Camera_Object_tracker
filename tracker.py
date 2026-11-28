"""Frame overlays. Tracker identities themselves are supplied by ByteTrack."""
from __future__ import annotations
import cv2

VEHICLES = {'car', 'truck', 'bus', 'motorcycle', 'bicycle'}


def annotate(frame, objects, show_trails=True):
    for obj in objects:
        x1, y1, x2, y2 = obj['bbox']
        color = (64, 210, 150) if obj['class'] == 'person' else (255, 173, 68)
        cv2.rectangle(frame, (x1,y1), (x2,y2), color, 2)
        label = f"{obj['class']} #{obj['id']}  {obj['confidence']:.0%}  {obj['direction']}  {obj['duration']:.1f}s"
        font = cv2.FONT_HERSHEY_SIMPLEX
        scale = 0.48
        w,h = cv2.getTextSize(label,font,scale,1)[0]
        top = max(h+6,y1-6)
        cv2.rectangle(frame, (x1,top-h-6), (x1+w+8,top+3), color, -1)
        cv2.putText(frame,label,(x1+4,top-3),font,scale,(15,20,25),1,cv2.LINE_AA)
        if show_trails:
            points = obj.get('trail',[])
            for a,b in zip(points,points[1:]):
                cv2.line(frame,a,b,color,2,cv2.LINE_AA)
    return frame
