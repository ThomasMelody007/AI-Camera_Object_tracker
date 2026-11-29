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
