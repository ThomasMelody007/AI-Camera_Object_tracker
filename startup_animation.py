"""Standalone ARGUS optical awakening preview."""
import math
import random
import sys
import time
from PySide6.QtCore import Qt, QTimer, QRectF
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import QApplication, QWidget

NAME = "ARGUSINTELLIGENCE"
DURATION = 10.0

def ease(x):
    x=max(0.,min(1.,x))
    return x*x*(3-2*x)

class Preview(QWidget):
    def __init__(self, integrated=False):
        super().__init__()
        self.integrated=integrated
        self.status='INITIALISING APPLICATION'
        self.progress=0
        self.ready=False
        self.setWindowTitle("ARGUS | Optical Awakening")
        self.resize(1000,680)
        self.setMinimumSize(640,440)
        self.rng=random.Random(47)
        self.eye=[]
        for y in range(-120,121,8):
            for x in range(-300,301,6):
                u=x/300
                upper=-112*(1-u*u)-12*u
                lower=112*(1-u*u)-12*u
                thick=32*(1-abs(u))**.65
                r=math.hypot(x,y)
                a=math.atan2(y,x)
                lid=upper<=y<=upper+thick or lower-thick<=y<=lower
                ring=60<=r<=83 and abs(math.sin(a*2))>.19
                tick=(abs(x)<=6 and 58<=abs(y)<=98) or (abs(y)<=4 and 58<=abs(x)<=98)
                if lid or ring or tick:
                    self.eye.append((x,y, int(165+85*(.5+.5*math.cos(x*.015+y*.035)))))
        self.rng.shuffle(self.eye)
        self.start=time.monotonic()
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.update)
        self.timer.start(16)

    def keyPressEvent(self,event):
        if self.integrated:
            return
        if event.key()==Qt.Key.Key_Escape:
            self.close()
        elif event.key()==Qt.Key.Key_R:
            self.start=time.monotonic()
            self.timer.start(16)
            self.update()

    def paintEvent(self,event):
        t=min(DURATION,time.monotonic()-self.start)
        p=QPainter(self)
        p.fillRect(self.rect(),QColor('#030405'))
        scale=min(self.width()/1000,self.height()/680)
        p.translate((self.width()-1000*scale)/2,(self.height()-680*scale)/2)
        p.scale(scale,scale)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        center=Qt.AlignmentFlag.AlignCenter
        if t<2.5:
            p.setOpacity(ease(t/.65)*(1-ease((t-1.65)/.85)))
            p.setPen(QColor('#f1f2f3'))
            font=QFont('Segoe UI',30)
            font.setWeight(QFont.Weight.DemiBold)
            p.setFont(font)
            p.drawText(QRectF(0,250,1000,70),center,'ARGUS Intelligence')
            p.setFont(QFont('Segoe UI', 10))
            p.setPen(QColor('#85898e'))
            p.drawText(QRectF(0,320,1000,24),center,'P R E S E N T S')
            p.setOpacity(1)
        if t>=1.65:
            p.setFont(QFont('Consolas',8))
            morph=ease((t-1.65)/1.5)
            gather=ease((t-4.8)/2.6)
            cells={}
            n=len(self.eye)
            for i,(ex,ey,shade) in enumerate(self.eye):
                z=1-2*(i+.5)/n
                a=i*2.399963+t*.9
                r=math.sqrt(max(0,1-z*z))
                xx=r*math.cos(a)
                yy=z
                zz=r*math.sin(a)
                radius=155+30*math.sin(t*1.4)
                depth=3/(3-zz)
                sx=xx*radius*depth
                sy=yy*radius*depth
                startx=((i%len(NAME))-(len(NAME)-1)/2)*17
                x=startx+(sx-startx)*morph
                y=sy*morph
                x+=(ex-x)*gather
                y+=(ey-y)*gather
                light=int(75+165*(zz+1)/2)
                light=int(light+(shade-light)*gather)
                light=int(light*ease((t-1.65)/.7))
                key=(round(x/6),round(y/8))
                if key not in cells or cells[key][0]<light:
                    cells[key]=(light,NAME[i%len(NAME)])
            for (x,y),(light,ch) in cells.items():
                p.setPen(QColor(light,light,light))
                p.drawText(500+x*6,275+y*8,ch)
        if t>=7:
            p.setOpacity(ease((t-7)/1.3))
            p.setPen(QColor('#f1f2f3'))
            font=QFont('Segoe UI',34)
            font.setWeight(QFont.Weight.DemiBold)
            p.setFont(font)
            p.drawText(QRectF(0,420,1000,70),center,'ARGUS Vision')
            p.setFont(QFont('Segoe UI',12))
            p.setPen(QColor('#85898e'))
            p.drawText(QRectF(0,487,1000,30),center,'Intelligence through observation.')
            p.setOpacity(1)
        p.setFont(QFont('Consolas',10))
        p.setPen(QColor('#777d83'))
        status=('INITIALISING' if t<2 else 'SIGNAL ACQUISITION' if t<4.8 else 'OPTICAL RECONSTRUCTION' if t<7.4 else 'VISION ONLINE')
        if self.integrated:
            status=self.status
        progress=self.progress if self.integrated else int(t/DURATION*100)
        p.drawText(70,595,status if self.integrated else status+'  /  PREVIEW')
        p.drawText(875,595,f'{progress:3d}%')
        p.fillRect(70,610,860,1,QColor('#26292d'))
        p.fillRect(70,610,int(860*progress/100),1,QColor('#c6c9cc'))
        if not self.integrated:
            p.drawText(70,650,'R  REPLAY     ESC  CLOSE')
        p.end()
        if t>=DURATION and not self.integrated:
            self.timer.stop()

if __name__=='__main__':
    app=QApplication(sys.argv)
    window=Preview()
    window.show()
    sys.exit(app.exec())
