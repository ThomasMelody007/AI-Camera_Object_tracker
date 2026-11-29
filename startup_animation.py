"""Independent ARGUS startup concept. No camera or AI initialization."""
import math
import random
import sys
import time
from pathlib import Path
from PySide6.QtCore import Qt, QTimer, QRectF
from PySide6.QtGui import QColor, QFont, QPainter, QPixmap, QPen
from PySide6.QtWidgets import QApplication, QWidget

NAME = "ARGUSINTELLIGENCE"
N = 1400
DURATION = 12.0

def ease(x):
    x = max(0., min(1., x))
    return x*x*(3-2*x)

class Preview(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ARGUS Intelligence | Startup preview")
        self.resize(1000, 680)
        self.setMinimumSize(640, 440)
        rng = random.Random(47)
        self.points = []
        for i in range(N):
            y = rng.uniform(-1, 1)
            a = rng.uniform(0, math.tau)
            r = .22 if y < .55 else .22*(1-y)/.45
            if i % 9 == 0 and y < -.55:
                r += .23*(-y-.55)/.45
                a = (i % 4)*math.pi/2
            self.points.append((r*math.cos(a), y, r*math.sin(a), rng.uniform(0,math.tau), rng.uniform(40,350)))
        self.logo = QPixmap(str(Path(__file__).parent/'assets'/'argus_logo.png'))
        self.start = time.monotonic()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update)
        self.timer.start(16)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.close()
        elif event.key() == Qt.Key.Key_R:
            self.start = time.monotonic()

    def paintEvent(self, event):
        t = min(DURATION, time.monotonic()-self.start)
        p = QPainter(self)
        p.fillRect(self.rect(), QColor('black'))
        scale = min(self.width()/1000, self.height()/680)
        p.translate((self.width()-1000*scale)/2,(self.height()-680*scale)/2)
        p.scale(scale,scale)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QColor('#eeeeee'))
        if t < 2:
            p.setOpacity(ease(t/.6))
            p.setFont(QFont('Consolas', 42))
            p.drawText(QRectF(0,180,1000,80),Qt.AlignmentFlag.AlignCenter,'A R G U S')
            p.setFont(QFont('Consolas', 22))
            p.drawText(QRectF(0,255,1000,60),Qt.AlignmentFlag.AlignCenter,'I N T E L L I G E N C E')
            p.setOpacity(1)
        elif t < 10:
            p.setFont(QFont('Consolas', 9))
            morph=ease((t-2)/2)
            launch=max(0,min(1,(t-5)/2))
            angle=t*1.5
            burst=ease((t-7)/.8)
            gather=ease((t-8)/2)
            cells={}
            for i,(x,y,z,a,r) in enumerate(self.points):
                xx=x*math.cos(angle)-z*math.sin(angle)
                zz=x*math.sin(angle)+z*math.cos(angle)
                depth=3/(3+zz)
                rx=500+xx*210*depth
                ry=270-y*180*depth-390*launch**2
                sx=500+((i%len(NAME))-(len(NAME)-1)/2)*20
                sy=225 if i%len(NAME)<5 else 285
                px=sx+(rx-sx)*morph
                py=sy+(ry-sy)*morph
                if t>=7:
                    px=500+math.cos(a)*r*burst
                    py=40+math.sin(a)*r*burst
                    theta=i*math.tau/N*2
                    if i<N*.65:
                        ex=500+230*math.cos(theta)
                        ey=270+100*math.sin(theta)*abs(math.sin(theta))
                    else:
                        ex=500+70*math.cos(theta*3)
                        ey=270+70*math.sin(theta*3)
                    px+=(ex-px)*gather
                    py+=(ey-py)*gather
                shade=int(120+120*max(0,min(1,(zz+.4)/.8)))
                key=(round(px/8),round(py/12))
                if key not in cells or cells[key][0]<shade:
                    cells[key]=(shade,NAME[i%len(NAME)])
            for (x,y),(shade,ch) in cells.items():
                p.setPen(QColor(shade,shade,shade))
                p.drawText(x*8,y*12,ch)
            if 4.5<t<7:
                for i in range(150):
                    age=((i/150+t*2)%1)
                    px=500+math.sin(i*17+t*25)*age*45
                    py=455-390*launch**2+age*120
                    shade=int(220*(1-age))
                    p.setPen(QColor(shade,shade,shade))
                    p.drawText(int(px),int(py),'.:+*'[i%4])
        else:
            p.setOpacity(ease((t-10)/.8))
            if not self.logo.isNull():
                logo=self.logo.scaled(480,270,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation)
                p.drawPixmap(500-logo.width()//2,80,logo)
            else:
                from PySide6.QtGui import QPainterPath
                p.setPen(QPen(QColor('#dddddd'),5))
                path=QPainterPath()
                path.moveTo(270,215)
                path.quadTo(500,-10,730,215)
                path.quadTo(500,440,270,215)
                p.drawPath(path)
                p.drawEllipse(QRectF(435,150,130,130))
                for a in range(4):
                    theta=a*math.pi/2
                    p.drawLine(int(500+58*math.cos(theta)),int(215+58*math.sin(theta)),int(500+78*math.cos(theta)),int(215+78*math.sin(theta)))
            p.setPen(QColor('#eeeeee'))
            p.setFont(QFont('Consolas',40))
            p.drawText(QRectF(0,365,1000,60),Qt.AlignmentFlag.AlignCenter,'A R G U S')
            p.setFont(QFont('Consolas',22))
            p.drawText(QRectF(0,425,1000,40),Qt.AlignmentFlag.AlignCenter,'V I S I O N')
            p.setOpacity(1)
        p.setFont(QFont('Consolas',11))
        p.setPen(QColor('#999999'))
        stages=['Initialising ARGUS architecture','Checking system resources','Verifying model files','Preparing vision engine','Loading camera profiles','Initialising workspace']
        count=min(len(stages),int(t/1.8)+1)
        for i,s in enumerate(stages[:count][-3:]):
            p.drawText(90,510+i*22,'> '+s)
            p.drawText(820,510+i*22,'[ DEMO ]')
        p.fillRect(90,585,820,2,QColor('#333333'))
        p.fillRect(90,585,int(820*t/DURATION),2,QColor('#dddddd'))
        p.drawText(90,610,'PREVIEW ONLY' if t<DURATION else 'SEQUENCE COMPLETE')
        p.drawText(860,610,f'{int(t/DURATION*100)}%')
        p.drawText(90,650,'R: Replay   ESC: Close')
        p.end()

if __name__ == '__main__':
    app=QApplication(sys.argv)
    window=Preview()
    window.show()
    sys.exit(app.exec())
