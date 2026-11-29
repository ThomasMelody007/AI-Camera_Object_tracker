"""Session-local ground-plane analytics."""
import cv2
import numpy as np
from math import hypot

class Analytics:
    def __init__(self):
        self.reset(None)
    def reset(self, spec):
        self.spec=spec
        self.previous={}
        self.forward=self.backward=self.entries=self.exits=self.inside=0
        self.matrix=None
        if spec and spec[0]=='Calibration':
            _,points,width,height=spec
            self.matrix=cv2.getPerspectiveTransform(np.float32(points),np.float32([(0,0),(width,0),(width,height),(0,height)]))
    def update(self, objects, now, shape, spec):
        self.alert_events=[]
        if spec != self.spec:self.reset(spec)
        if not spec:return
        mode,points,_,_=spec
        h,w=shape[:2]
        active=set()
        self.inside=0
        for obj in objects:
            tid=obj['id'];active.add(tid)
            x1,y1,x2,y2=obj['bbox']
            p=((x1+x2)/2/w,y2/h)
            old=self.previous.get(tid)
            if mode=='Calibration':
                contour=np.float32(points)
                if cv2.pointPolygonTest(contour,p,False)<0:
                    self.previous.pop(tid,None);continue
                q=cv2.perspectiveTransform(np.float32([[p]]),self.matrix)[0,0]
                distance=0 if old is None else old[2]
                if old and 0<now-old[1]<=2:
                    step=hypot(*(q-old[0]))
                    if step>=0.02:
                        distance+=step
                        obj['speed_mps']=step/(now-old[1])
                    else:obj['speed_mps']=0.0
                obj['distance_m']=distance
                self.previous[tid]=(q,now,distance)
            elif mode=='Crossing line':
                a,b=points
                side=(b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])
                if abs(side)<0.001:continue
                if old and side*old[0]<0:
                    prev=old[1]
                    ratio=old[0]/(old[0]-side)
                    cross=(prev[0]+ratio*(p[0]-prev[0]),prev[1]+ratio*(p[1]-prev[1]))
                    along=((cross[0]-a[0])*(b[0]-a[0])+(cross[1]-a[1])*(b[1]-a[1]))/((b[0]-a[0])**2+(b[1]-a[1])**2)
                    if 0<=along<=1:
                        self.alert_events.append(('Line crossing',obj))
                        if side>0:self.forward+=1
                        else:self.backward+=1
                self.previous[tid]=(side,p)
            else:
                inside=cv2.pointPolygonTest(np.float32(points),p,False)>=0
                self.inside+=int(inside)
                if old is not None and old!=inside:
                    self.alert_events.append(('Zone entry' if inside else 'Zone exit',obj))
                    if inside:self.entries+=1
                    else:self.exits+=1
                self.previous[tid]=inside
        self.previous={k:v for k,v in self.previous.items() if k in active}
    def draw(self,frame):
        if not self.spec:return
        mode,points,_,_=self.spec
        h,w=frame.shape[:2]
        pts=np.int32([(x*w,y*h) for x,y in points])
        cv2.polylines(frame,[pts],mode!='Crossing line',(0,220,255),2)
    def summary(self):
        return f'Line A→B: {self.forward} | B→A: {self.backward} | Zone inside: {self.inside} | Entered: {self.entries} | Left: {self.exits}'
