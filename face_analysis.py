"""Local face detection only; no identity matching or biometric storage."""
from pathlib import Path
from urllib.request import urlopen
import cv2
from collections import deque
from math import hypot
from threading import Lock
MODEL_LOCK=Lock()

MODEL=Path.home()/'.ai_camera_tracker'/'models'/'face_detection_yunet_2023mar.onnx'
URL='https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx'

class FaceAnalysis:
    def __init__(self):
        from bundled_models import bundled_model
        packaged=bundled_model(MODEL.name)
        if packaged is not None:
            self.detector=cv2.FaceDetectorYN.create(str(packaged),'',(320,320))
            return
        with MODEL_LOCK:
            if not MODEL.is_file():
                MODEL.parent.mkdir(parents=True,exist_ok=True)
                with urlopen(URL,timeout=20) as response:
                    data=response.read(2_000_001)
                if not 10000<len(data)<=2_000_000:raise RuntimeError('Invalid YuNet model download')
                temp=MODEL.with_suffix('.tmp');temp.write_bytes(data);temp.replace(MODEL)
        self.detector=cv2.FaceDetectorYN.create(str(MODEL),'',(320,320))
    def detect(self,frame,confidence,resolution=640):
        h,w=frame.shape[:2];scale=min(1,max(320,min(640,int(resolution)))/max(w,h))
        sw,sh=max(1,round(w*scale)),max(1,round(h*scale))
        image=cv2.resize(frame,(sw,sh)) if (sw,sh)!=(w,h) else frame
        self.detector.setInputSize((sw,sh));self.detector.setScoreThreshold(float(confidence))
        _,faces=self.detector.detect(image)
        if faces is None:return []
        result=[]
        for face in faces:
            row=face.copy();row[:14:2]*=w/sw;row[1:14:2]*=h/sh;result.append(row)
        return result
    @staticmethod
    def draw(frame,faces,landmarks,tracks=None,show_ids=True,show_trails=False,focus=None):
        h,w=frame.shape[:2]
        for index,face in enumerate(faces):
            track=tracks[index] if tracks else None
            color=(0,255,255) if track and track['id']==focus else (255,190,30)
            x,y,bw,bh=map(int,face[:4]);a=(max(0,x),max(0,y));b=(min(w-1,x+bw),min(h-1,y+bh))
            if b[0]<=a[0] or b[1]<=a[1]:continue
            cv2.rectangle(frame,a,b,color,3 if track and track['id']==focus else 2)
            cv2.putText(frame,f"Face #{track['id']} {face[14]:.0%}" if track and show_ids else f'Face {face[14]:.0%}',(a[0],max(15,a[1]-5)),cv2.FONT_HERSHEY_SIMPLEX,.5,(255,190,30),1,cv2.LINE_AA)
            if track and show_trails:
                points=list(track['trail'])
                for p,q in zip(points,points[1:]):cv2.line(frame,p,q,color,2)
            if landmarks:
                for i in range(4,14,2):cv2.circle(frame,(int(face[i]),int(face[i+1])),2,(0,220,255),-1)

class FaceTracks:
    """Short-lived geometric association; no face embeddings or identity matching."""
    def __init__(self):
        self.active={};self.total=0;self.peak=0
    def update(self,faces,now):
        self.active={k:v for k,v in self.active.items() if now-v['last']<=0.8}
        centers=[(int(f[0]+f[2]/2),int(f[1]+f[3]/2)) for f in faces]
        candidates=[]
        for i,(face,center) in enumerate(zip(faces,centers)):
            for k,t in self.active.items():
                distance=hypot(center[0]-t['center'][0],center[1]-t['center'][1])
                limit=max(20,0.65*max(float(face[2]),float(face[3]),t['size']))
                if distance<=limit:candidates.append((distance/limit,i,k))
        matches={};used=set()
        for _,i,k in sorted(candidates):
            if i not in matches and k not in used:matches[i]=k;used.add(k)
        rows=[]
        for i,(face,center) in enumerate(zip(faces,centers)):
            k=matches.get(i)
            if k is None:
                self.total+=1;k=self.total
                self.active[k]={'id':k,'first':now,'last':now,'trail':deque(maxlen=40)}
            t=self.active[k];t.update(center=center,size=max(float(face[2]),float(face[3])),last=now,confidence=float(face[14]),duration=now-t['first'])
            t['trail'].append(center);rows.append(t)
        self.peak=max(self.peak,len(rows))
        return rows

def mask_faces(frame,faces,mode,strength=80,padding=30):
    """Mask detected rectangles in place; detection misses are not anonymised."""
    if mode=='Normal':return
    h,w=frame.shape[:2]
    for face in faces:
        x,y,bw,bh=map(float,face[:4])
        pad=max(0,min(100,padding))/100
        x1=max(0,int(x-bw*pad));y1=max(0,int(y-bh*pad))
        x2=min(w,int(x+bw*(1+pad)+1));y2=min(h,int(y+bh*(1+pad)+1))
        if x2<=x1 or y2<=y1:continue
        roi=frame[y1:y2,x1:x2]
        if mode=='Blackout':roi[:]=0
        elif mode=='Blur':
            rh,rw=roi.shape[:2]
            scale=min(1.0,64/max(rh,rw))
            sw,sh=max(1,round(rw*scale)),max(1,round(rh*scale))
            small=cv2.resize(roi,(sw,sh),interpolation=cv2.INTER_AREA)
            sigma=max(0.8,min(sh,sw)*max(10,min(100,strength))/250)
            blurred=cv2.GaussianBlur(small,(0,0),sigma)
            roi[:]=cv2.resize(blurred,(rw,rh),interpolation=cv2.INTER_LINEAR)
        elif mode=='Pixelate':
            cells=max(2,round(24-22*strength/100))
            small=cv2.resize(roi,(min(cells,roi.shape[1]),min(cells,roi.shape[0])),interpolation=cv2.INTER_AREA)
            roi[:]=cv2.resize(small,(roi.shape[1],roi.shape[0]),interpolation=cv2.INTER_NEAREST)
