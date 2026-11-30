"""Show the approved animation before importing the tracking workspace."""
import logging
import sys
import time
from pathlib import Path
from PySide6.QtCore import QThread, Signal, QTimer, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMessageBox
from startup_animation import Preview, DURATION

class StartupChecks(QThread):
    progress = Signal(str, int)
    failed = Signal(str)
    def run(self):
        try:
            self.progress.emit('CHECKING SYSTEM RESOURCES',15)
            import psutil
            memory=psutil.virtual_memory()
            logging.info('Startup: available memory %s bytes',memory.available)
            self.progress.emit('VERIFYING MODEL FILES',30)
            from bundled_models import bundled_model
            for name in ('yolo26n.pt','face_detection_yunet_2023mar.onnx'):
                path=bundled_model(name)
                if path is not None and path.stat().st_size==0:
                    raise RuntimeError('Empty bundled model: '+name)
            self.progress.emit('LOADING VISION DEPENDENCIES',45)
            import cv2
            import numpy
            import torch
            import torchvision
            import ultralytics
            logging.info('Startup: vision dependencies imported')
            self.progress.emit('PREPARING WORKSPACE',75)
        except Exception as exc:
            logging.exception('Startup checks failed')
            self.failed.emit(str(exc))

def launch_application():
    app=QApplication.instance() or QApplication([])
    app.setApplicationName('ARGUS Vision')
    app.setOrganizationName('ARGUS Intelligence')
    icon=Path(__file__).resolve().parent/'assets'/'argus_logo.png'
    if icon.exists():
        app.setWindowIcon(QIcon(str(icon)))
    app.setQuitOnLastWindowClosed(False)
    splash=Preview(integrated=True)
    splash.setWindowFlag(Qt.WindowType.FramelessWindowHint)
    splash.show()
    checks=StartupChecks()
    state={'window':None,'failed':False}
    smoke='--smoke-test' in sys.argv
    def progress(message,value):
        splash.status=message
        splash.progress=value
        splash.update()
    def fail(message):
        state['failed']=True
        splash.close()
        if not smoke:
            QMessageBox.critical(None,'ARGUS Vision','Startup failed: '+message+'\nSee application.log for details.')
        app.exit(1)
    def prepare():
        if state['failed']:
            return
        try:
            progress('LOADING CAMERA WORKSPACE',85)
            app.processEvents()
            from interface import MainWindow
            state['window']=MainWindow()
            progress('VISION ONLINE',100)
            logging.info('Startup: workspace ready')
        except Exception as exc:
            logging.exception('Workspace initialisation failed')
            fail(str(exc))
    def finish():
        if state['failed'] or state['window'] is None:
            return
        if time.monotonic()-splash.start<DURATION:
            return
        timer.stop()
        state['window'].show()
        splash.timer.stop()
        splash.close()
        app.setQuitOnLastWindowClosed(True)
        if smoke:
            QTimer.singleShot(1500,app.quit)
    checks.progress.connect(progress)
    checks.failed.connect(fail)
    checks.finished.connect(prepare)
    timer=QTimer()
    timer.timeout.connect(finish)
    timer.start(50)
    QTimer.singleShot(0,checks.start)
    result=app.exec()
    checks.wait()
    return result
