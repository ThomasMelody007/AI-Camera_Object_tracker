"""Nonblocking system-wide resource sampling."""
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QLabel
try:
    import psutil
except ImportError:
    psutil=None

class SystemMonitor(QLabel):
    def __init__(self,parent=None):
        super().__init__('System monitoring starting…',parent)
        self.setObjectName('metric')
        self.timer=QTimer(self);self.timer.timeout.connect(self.sample)
        if psutil:
            psutil.cpu_percent(interval=None);self.timer.start(1000)
        else:self.setText('System monitoring unavailable — run install.bat')
    def sample(self):
        cpu=psutil.cpu_percent(interval=None);ram=psutil.virtual_memory()
        self.setText(f'System CPU: {cpu:.0f}%  |  RAM: {ram.used/1024**3:.1f} / {ram.total/1024**3:.1f} GiB ({ram.percent:.0f}%)')

from collections import deque
from PySide6.QtWidgets import QDialog,QVBoxLayout,QCheckBox,QComboBox,QPushButton
from PySide6.QtGui import QPainter,QPen,QColor
from PySide6.QtCore import QPointF

class HistoryPlot(QLabel):
    def __init__(self,history,keys):
        super().__init__();self.history=history;self.keys=keys;self.setMinimumHeight(130)
    def paintEvent(self,event):
        painter=QPainter(self);painter.fillRect(self.rect(),QColor('#101722'))
        colors=['#6ee7c0','#60a5fa','#facc15']
        rows=list(self.history);w=self.width();h=self.height()
        for j,key in enumerate(self.keys):
            color=QColor(colors[j]);painter.setPen(color)
            values=[row.get(key) for row in rows];valid=[v for v in values if v is not None]
            painter.drawText(8+j*(w//len(self.keys)),18,f'{key}: {valid[-1]:.1f}' if valid else key+': —')
            scale=max(1,max(valid,default=1));painter.setPen(QPen(color,2))
            last=None
            for i,v in enumerate(values):
                point=QPointF(8+i*(w-16)/max(1,len(values)-1),h-8-v/scale*(h-36)) if v is not None else None
                if last is not None and point is not None:painter.drawLine(last,point)
                last=point
        painter.end()

class PerformancePanel(QLabel):
    def __init__(self,worker_getter,parent=None):
        super().__init__('Performance: manual',parent)
        self.get_worker=worker_getter;self.history=deque(maxlen=300);self.latest={};self.auto=False;self.priority='Normal';self.high=0;self.low=0;self.extra=0;self.last_worker=None
        self.timer=QTimer(self);self.timer.timeout.connect(self.sample);self.timer.start(1000)
        if psutil:psutil.cpu_percent(interval=None)
    def update_counts(self,counts):
        self.latest={k:counts.get(k) for k in ('objects','people','vehicles','fps','inference_ms')}
    def sample(self):
        worker=self.get_worker()
        if worker is not self.last_worker:
            self.last_worker=worker;self.extra=0;self.high=0;self.low=0;self.history.clear()
        active=bool(worker and worker.isRunning() and not worker.paused)
        cpu=psutil.cpu_percent(interval=None) if psutil else None
        ram=psutil.virtual_memory().percent if psutil else None
        row=dict(self.latest) if active else {}
        row.update(CPU=cpu,RAM=ram);self.history.append(row)
        if not active:
            self.latest={};self.setText('Performance: idle');return
        if self.auto and cpu is not None:
            threshold={'High':95,'Normal':85,'Low':75}[self.priority]
            self.high=self.high+1 if cpu>=threshold else 0
            self.low=self.low+1 if cpu<55 else 0
            if self.high>=3:self.extra=min(4,self.extra+1);self.high=0
            if self.low>=8:self.extra=max(0,self.extra-1);self.low=0
        else:self.extra=0
        worker.auto_extra=self.extra
        warning=' | High CPU' if cpu is not None and cpu>=90 else ''
        if self.latest.get('fps') is not None and self.latest['fps']<10:warning+=' | Low FPS'
        self.setText(f"Performance: {'Auto' if self.auto else 'Manual'} | Skip +{self.extra}{warning}")
    def open(self):
        dialog=QDialog(self);dialog.setWindowTitle('Performance & history — last 5 minutes');dialog.resize(650,530)
        layout=QVBoxLayout(dialog);auto=QCheckBox('Automatic optimisation');auto.setChecked(self.auto)
        auto.toggled.connect(self.set_auto);layout.addWidget(auto)
        priority=QComboBox();priority.addItems(['High','Normal','Low']);priority.setCurrentText(self.priority);priority.currentTextChanged.connect(self.set_priority);layout.addWidget(priority)
        layout.addWidget(QLabel('Priority controls CPU threshold. Graph lines independently scaled; latest values shown.'))
        plots=[HistoryPlot(self.history,keys) for keys in [('CPU','RAM'),('fps','inference_ms'),('objects','people','vehicles')]]
        for plot in plots:layout.addWidget(plot)
        timer=QTimer(dialog);timer.timeout.connect(lambda:[plot.update() for plot in plots]);timer.start(1000)
        close=QPushButton('Close');close.clicked.connect(dialog.accept);layout.addWidget(close);dialog.exec()
    def set_auto(self,value):
        self.auto=value
        if not value:
            self.extra=0;self.high=0;self.low=0
            worker=self.get_worker()
            if worker:worker.auto_extra=0
    def set_priority(self,value):
        self.priority=value;self.high=0;self.low=0
