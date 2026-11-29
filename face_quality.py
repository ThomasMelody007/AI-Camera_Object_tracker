"""Heuristic face image quality, not identity or appearance."""
import cv2
import numpy as np

def quality(frame,face):
    x,y,w,h=map(float,face[:4])
    roi=frame[max(0,int(y)):max(0,min(frame.shape[0],int(y+h))),max(0,int(x)):max(0,min(frame.shape[1],int(x+w)))]
    if not roi.size:return (0,0,0,0,0)
    gray=cv2.cvtColor(roi,cv2.COLOR_BGR2GRAY)
    h0,w0=gray.shape;scale=min(1.,128/max(h0,w0))
    if scale<1:gray=cv2.resize(gray,(max(1,round(w0*scale)),max(1,round(h0*scale))),interpolation=cv2.INTER_AREA)
    sharp=min(100.,float(cv2.Laplacian(gray,cv2.CV_64F).var())/2)
    light=max(0.,100-abs(float(gray.mean())-128)*.65-50*float(np.mean((gray<15)|(gray>240))))
    size=max(0.,min(100.,min(w,h)/1.2))
    a,b,n=map(np.asarray,(face[4:6],face[6:8],face[8:10]))
    span=float(np.linalg.norm(b-a))
    align=max(0.,100-200*abs(float(np.dot(n-(a+b)/2,(b-a)/span)))/span) if span>=1 else 0.
    return tuple(round(v) for v in ((sharp+light+size+align)/4,sharp,light,size,align))
