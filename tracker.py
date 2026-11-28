"""Frame overlays. Tracker identities themselves are supplied by ByteTrack."""
from __future__ import annotations
import cv2

VEHICLES = {'car', 'truck', 'bus', 'motorcycle', 'bicycle'}


def annotate(frame, objects, show_trails=True, focus_id=None, thickness=2, show_labels=True, palette='Default'):
    for obj in objects:
        x1, y1, x2, y2 = obj['bbox']
        color = (64, 210, 150) if obj['class'] == 'person' else (255, 173, 68)
        color = {'Cyan':(255,220,0),'Green':(70,230,70),'Magenta':(220,70,230)}.get(palette,color)
        focused = obj['id'] == focus_id
        if focused: color = (0, 220, 255)
        cv2.rectangle(frame, (x1,y1), (x2,y2), color, thickness + (2 if focused else 0))
        label = f"{obj['class']} #{obj['id']}  {obj['confidence']:.0%}  {obj['direction']}  {obj['duration']:.1f}s"
        if 'distance_m' in obj:
            unit=obj.get('speed_unit','mph')
            speed=obj.get('speed_mps')
            label += f"  {obj['distance_m']:.1f}m"
            if speed is not None:label += f"  {speed*{'mph':2.23694,'km/h':3.6,'m/s':1}[unit]:.1f} {unit}"
        font = cv2.FONT_HERSHEY_SIMPLEX
        scale = 0.48
        w,h = cv2.getTextSize(label,font,scale,1)[0]
        top = max(h+6,y1-6)
        if show_labels:
            cv2.rectangle(frame, (x1,top-h-6), (x1+w+8,top+3), color, -1)
            cv2.putText(frame,label,(x1+4,top-3),font,scale,(15,20,25),1,cv2.LINE_AA)
        if show_trails:
            points = obj.get('trail',[])
            for a,b in zip(points,points[1:]):
                cv2.line(frame,a,b,color,2,cv2.LINE_AA)
    return frame
