"""Local face detection only; no identity matching or biometric storage."""
from pathlib import Path
from urllib.request import urlopen
import cv2

MODEL=Path.home()/'.ai_camera_tracker'/'models'/'face_detection_yunet_2023mar.onnx'
URL='https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx'

class FaceAnalysis:
    def __init__(self):
        if not MODEL.is_file():
            MODEL.parent.mkdir(parents=True,exist_ok=True)
            with urlopen(URL,timeout=20) as response:
                data=response.read(2_000_001)
            if not 10000<len(data)<=2_000_000:raise RuntimeError('Invalid YuNet model download')
            temp=MODEL.with_suffix('.tmp');temp.write_bytes(data);temp.replace(MODEL)
        self.detector=cv2.FaceDetectorYN.create(str(MODEL),'',(320,320))
    def detect(self,frame,confidence):
        h,w=frame.shape[:2];scale=min(1,640/max(w,h))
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
    def draw(frame,faces,landmarks):
        h,w=frame.shape[:2]
        for face in faces:
            x,y,bw,bh=map(int,face[:4]);a=(max(0,x),max(0,y));b=(min(w-1,x+bw),min(h-1,y+bh))
            if b[0]<=a[0] or b[1]<=a[1]:continue
            cv2.rectangle(frame,a,b,(255,190,30),2)
            cv2.putText(frame,f'Face {face[14]:.0%}',(a[0],max(15,a[1]-5)),cv2.FONT_HERSHEY_SIMPLEX,.5,(255,190,30),1,cv2.LINE_AA)
            if landmarks:
                for i in range(4,14,2):cv2.circle(frame,(int(face[i]),int(face[i+1])),2,(0,220,255),-1)
