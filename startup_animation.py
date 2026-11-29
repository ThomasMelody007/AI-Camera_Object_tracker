"""Independent ARGUS startup concept. No camera or AI initialization."""
import math
import random
import sys
import time
from PySide6.QtCore import Qt, QTimer, QRectF
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import QApplication, QWidget

NAME = "ARGUSINTELLIGENCE"
N = 2400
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
        self.eye = []
        for x in range(-280, 281, 7):
            for y in range(-115, 116, 10):
                u=x/280
                top=-100*(1-u*u)-12*u
                bottom=100*(1-u*u)-12*u
                thickness=30*(1-abs(u))**.6
                r=math.hypot(x,y)
                a=math.atan2(y,x)
                lid=(top<=y<=top+thickness or bottom-thickness<=y<=bottom)
                ring=53<=r<=76 and abs(math.sin(a*2))>.19
                tick=(abs(x)<=7 and 51<=abs(y)<=88) or (abs(y)<=5 and 51<=abs(x)<=88)
                if lid or ring or tick:
                    shade=int(155+90*(.5+.5*math.sin(x*.035+y*.06)))
                    self.eye.append((500+x,260+y,shade))
        rng.shuffle(self.eye)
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
        elapsed = time.monotonic()-self.start
        t = min(DURATION, elapsed)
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
        else:
            p.setFont(QFont('Consolas', 8))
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
                ry=270-y*180*depth-230*launch**2
                sx=500+((i%len(NAME))-(len(NAME)-1)/2)*20
                sy=225 if i%len(NAME)<5 else 285
                px=sx+(rx-sx)*morph
                py=sy+(ry-sy)*morph
                shade=int(120+120*max(0,min(1,(zz+.4)/.8)))
                if t>=7:
                    # Start the burst at the actual final rocket coordinates.
                    angle7=7*1.5
                    xx7=x*math.cos(angle7)-z*math.sin(angle7)
                    zz7=x*math.sin(angle7)+z*math.cos(angle7)
                    depth7=3/(3+zz7)
                    px=500+xx7*210*depth7+math.cos(a)*r*burst
                    py=40-y*180*depth7+math.sin(a)*r*burst
                    ex,ey,target_shade=self.eye[i%len(self.eye)]
                    px+=(ex-px)*gather
                    py+=(ey-py)*gather
                    shade=int(shade+(target_shade-shade)*gather)
                if t>=10:
                    px,py,shade=self.eye[i%len(self.eye)]
                    shade=max(0,min(255,int(shade+9*math.sin(elapsed*3+px*.02))))
                key=(round(px/7),round(py/10))
                if key not in cells or cells[key][0]<shade:
                    cells[key]=(shade,NAME[i%len(NAME)])
            for (x,y),(shade,ch) in cells.items():
                p.setPen(QColor(shade,shade,shade))
                p.drawText(x*7,y*10,ch)
            if 4.5<t<7:
                for i in range(150):
                    age=((i/150+t*2)%1)
                    px=500+math.sin(i*17+t*25)*age*45
                    py=455-390*launch**2+age*120
                    shade=int(220*(1-age))
                    p.setPen(QColor(shade,shade,shade))
                    p.drawText(int(px),int(py),'.:+*'[i%4])
        if t>=10:
            p.setOpacity(ease((t-10)/1.3))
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
