"""Download complete official model files at build time, then validate inference."""
from pathlib import Path
from urllib.request import urlopen, Request
import time
import zipfile
import cv2
import numpy as np
from ultralytics import YOLO
import torch
import torchvision
print('Torch:',torch.__version__,'Torchvision:',torchvision.__version__)
assert torchvision.ops.nms(torch.tensor([[0.,0.,10.,10.],[1.,1.,9.,9.]]),torch.tensor([.9,.8]),.5).tolist()==[0]

root=Path('models')
root.mkdir(exist_ok=True)
def fetch(name,url,minimum,maximum):
    path=root/name
    for attempt in range(3):
        try:
            with urlopen(Request(url,headers={'User-Agent':'AI-Camera-Tracker-build'}),timeout=120) as response:
                data=response.read(maximum+1)
            if not minimum<=len(data)<=maximum:
                raise RuntimeError(f'Invalid model size: {name}')
            tmp=path.with_suffix('.tmp')
            tmp.write_bytes(data)
            tmp.replace(path)
            return path
        except Exception:
            if attempt==2: raise
            time.sleep(3*(attempt+1))
yolo=fetch('yolo26n.pt','https://github.com/ultralytics/assets/releases/download/v8.4.0/yolo26n.pt',1_000_000,30_000_000)
if not zipfile.is_zipfile(yolo): raise RuntimeError('Invalid YOLO checkpoint')
face=fetch('face_detection_yunet_2023mar.onnx','https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx',10_000,2_000_000)
frame=np.zeros((320,320,3),dtype=np.uint8)
YOLO(str(yolo)).track(frame,device='cpu',imgsz=320,tracker='bytetrack.yaml',persist=True,verbose=False)
cv2.FaceDetectorYN.create(str(face),'',(320,320)).detect(frame)
print('Both model inference checks passed.')
