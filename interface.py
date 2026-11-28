"""Qt desktop GUI, threaded camera processing, and session controls."""
from __future__ import annotations
import time
import cv2
from PySide6.QtCore import QThread, Signal, Qt, QTimer
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QLabel, QPushButton,
    QHBoxLayout, QVBoxLayout, QGridLayout, QComboBox, QSpinBox, QDoubleSpinBox,
    QCheckBox, QLineEdit, QFileDialog, QMessageBox, QGroupBox, QScrollArea)
from camera import open_camera, scan_cameras
from detector import Detector
from movement import Movement
from tracker import annotate, VEHICLES
from event_log import EventLog
from settings import Settings

STYLE = '''
QWidget {background:#0c111b;color:#e5ebf5;font:13px 'Segoe UI';}
QMainWindow {background:#0c111b;}
QGroupBox {border:1px solid #273244;border-radius:9px;margin-top:14px;padding:12px;font-weight:600;}
QGroupBox::title {subcontrol-origin:margin;left:10px;padding:0 5px;}
QPushButton {background:#233247;border:1px solid #34445b;border-radius:7px;padding:8px 13px;font-weight:600;}
QPushButton:hover {background:#30435d;}
QPushButton:disabled {color:#748095;background:#182232;}
QPushButton#start {background:#155e48;border-color:#238564;}
QPushButton#stop {background:#6a2934;border-color:#9b3846;}
QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox {background:#141d2d;border:1px solid #34445b;border-radius:6px;padding:6px;}
QLabel#metric {background:#162133;border:1px solid #2b3a52;border-radius:8px;padding:10px;font-weight:600;}
'''


class CameraWorker(QThread):
    frame_ready = Signal(QImage, dict)
    error = Signal(str)
    status = Signal(str)

    def __init__(self, config: Settings):
        super().__init__()
        self.config = config
        self.running = True
        self.paused = False
        self.events = EventLog()
        self.last_frame = None
        self.recording = False
        self.writer = None
        self.record_path = None

    def stop(self):
        self.running = False

    def run(self):
        capture = None
        try:
            self.status.emit('Loading model; the first run may download weights...')
            detector = Detector(self.config.model, self.config.device)
            self.status.emit('Opening camera...')
            capture = open_camera(self.config.source, self.config.width, self.config.height, self.config.camera_fps)
            motion = Movement()
            i = 0
            previous = time.perf_counter()
            detections = []
            self.status.emit('Tracking active')
            while self.running:
                if self.paused:
                    self.msleep(70)
                    previous = time.perf_counter()
                    continue
                ok, frame = capture.read()
                if not ok:
                    raise RuntimeError('Camera stopped providing frames. Check the source or network connection.')
                # Transform before inference so boxes, trails and text stay aligned.
                flip_code = {'Horizontal': 1, 'Vertical': 0, 'Both': -1}.get(self.config.flip)
                if flip_code is not None:
                    frame = cv2.flip(frame, flip_code)
                i += 1
                if i % self.config.process_every == 0:
                    detections = detector.track(frame, self.config.confidence, self.config.imgsz)
                    expired = motion.update(detections)
                    self.events.update(detections, expired, self.config.log_events)
                drawn = annotate(frame.copy(), detections, self.config.trails)
                now = time.perf_counter()
                fps = 1/max(now-previous, 1e-6)
                previous = now
                h,w,_ = drawn.shape
                if self.recording and self.writer is None and self.record_path:
                    codec = cv2.VideoWriter_fourcc(*'mp4v')
                    self.writer = cv2.VideoWriter(self.record_path, codec, float(max(5, min(self.config.camera_fps, 60))), (w, h))
                    if not self.writer.isOpened():
                        self.writer.release()
                        self.writer = None
                        self.recording = False
                        self.record_path = None
                        self.error.emit('Cannot create MP4 video at the selected path.')
                if self.recording and self.writer is not None:
                    self.writer.write(drawn)
                elif not self.recording and self.writer is not None:
                    self.writer.release()
                    self.writer = None
                    self.record_path = None
                self.last_frame = drawn.copy()
                rgb = cv2.cvtColor(drawn, cv2.COLOR_BGR2RGB)
                qimg = QImage(rgb.data,w,h,3*w,QImage.Format.Format_RGB888).copy()
                self.frame_ready.emit(qimg, {
                    'fps': fps, 'objects':len(detections),
                    'people':sum(o['class']=='person' for o in detections),
                    'vehicles':sum(o['class'] in VEHICLES for o in detections),
                    'unique':self.events.total, 'events':len(self.events.events),
                })
        except Exception as exc:
            self.error.emit(f'{type(exc).__name__}: {exc}')
        finally:
            if capture is not None:
                capture.release()
            if self.writer is not None:
                self.writer.release()
                self.writer = None
            self.status.emit('Stopped')


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.config = Settings.load()
        self.worker = None
        self.image = None
        self.setWindowTitle('AI Camera | Object Detection & Movement Tracking')
        self.resize(1320,840)
        self.setMinimumSize(960,600)
        self.setStyleSheet(STYLE)
        root = QWidget()
        self.setCentralWidget(root)
        layout = QHBoxLayout(root)
        layout.setSpacing(12)
        left = QVBoxLayout()
        layout.addLayout(left,3)
        header = QLabel('AI CAMERA  /  LIVE OBJECT TRACKING')
        header.setStyleSheet('font-size:20px;font-weight:800;color:#6ee7c0;padding:7px;')
        left.addWidget(header)
        self.video = QLabel('Select a camera and press START TRACKING')
        self.video.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.video.setMinimumSize(500,330)
        self.video.setStyleSheet('background:#050910;border:1px solid #273244;border-radius:11px;color:#718198;font-size:16px;')
        left.addWidget(self.video,1)
        metrics = QGridLayout()
        self.metric_labels = {}
        for index,(key,title) in enumerate([('fps','FPS'),('objects','LIVE OBJECTS'),('people','PEOPLE'),('vehicles','VEHICLES'),('unique','UNIQUE TRACKS'),('events','LOG EVENTS')]):
            lbl = QLabel(f'{title}\n—');lbl.setObjectName('metric');lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            metrics.addWidget(lbl,index//3,index%3);self.metric_labels[key]=(lbl,title)
        left.addLayout(metrics)
        self.message = QLabel('Ready — recordings and event logging are disabled by default.')
        self.message.setWordWrap(True)
        left.addWidget(self.message)
        panel = QWidget()
        panel.setMaximumWidth(370)
        right = QVBoxLayout(panel)
        layout.addWidget(panel,1)
        group = QGroupBox('CAMERA & SOURCE')
        grid = QGridLayout(group)
        self.source = QComboBox();self.source.setEditable(True)
        self.source.addItem('0');self.source.setCurrentText(self.config.source)
        grid.addWidget(QLabel('Camera index or stream URL'),0,0,1,2)
        grid.addWidget(self.source,1,0,1,2)
        scan = QPushButton('Find USB cameras');scan.clicked.connect(self.scan)
        grid.addWidget(scan,2,0,1,2)
        self.width = QSpinBox();self.width.setRange(320,3840);self.width.setValue(self.config.width)
        self.height = QSpinBox();self.height.setRange(240,2160);self.height.setValue(self.config.height)
        self.camera_fps = QSpinBox();self.camera_fps.setRange(5,120);self.camera_fps.setValue(self.config.camera_fps)
        grid.addWidget(QLabel('Width'),3,0);grid.addWidget(self.width,3,1)
        grid.addWidget(QLabel('Height'),4,0);grid.addWidget(self.height,4,1)
        grid.addWidget(QLabel('Requested FPS'),5,0);grid.addWidget(self.camera_fps,5,1)
        self.flip = QComboBox();self.flip.addItems(['Off','Horizontal','Vertical','Both'])
        self.flip.setCurrentText(self.config.flip)
        self.flip.setToolTip('Applied when tracking starts; stop and restart to change orientation.')
        grid.addWidget(QLabel('Flip video'),6,0);grid.addWidget(self.flip,6,1)
        right.addWidget(group)
        detection = QGroupBox('DETECTION SETTINGS')
        form = QGridLayout(detection)
        self.confidence=QDoubleSpinBox();self.confidence.setRange(0.1,0.95);self.confidence.setSingleStep(0.05);self.confidence.setDecimals(2);self.confidence.setValue(self.config.confidence)
        self.imgsz=QComboBox();self.imgsz.addItems(['320','416','512','640']);self.imgsz.setCurrentText(str(self.config.imgsz))
        self.device=QComboBox();self.device.addItems(['cpu','0']);self.device.setCurrentText(self.config.device)
        self.interval=QSpinBox();self.interval.setRange(1,5);self.interval.setValue(self.config.process_every)
        form.addWidget(QLabel('Confidence'),0,0);form.addWidget(self.confidence,0,1)
        form.addWidget(QLabel('Inference size'),1,0);form.addWidget(self.imgsz,1,1)
        form.addWidget(QLabel('Processor (0 = GPU)'),2,0);form.addWidget(self.device,2,1)
        form.addWidget(QLabel('Process every N frames'),3,0);form.addWidget(self.interval,3,1)
        self.trails=QCheckBox('Show movement trails');self.trails.setChecked(self.config.trails)
        self.logs=QCheckBox('Log entry/exit events');self.logs.setChecked(self.config.log_events)
        form.addWidget(self.trails,4,0,1,2);form.addWidget(self.logs,5,0,1,2)
        right.addWidget(detection)
        self.start=QPushButton('START TRACKING');self.start.setObjectName('start');self.start.clicked.connect(self.start_worker)
        self.pause=QPushButton('PAUSE');self.pause.setEnabled(False);self.pause.clicked.connect(self.toggle_pause)
        self.stop=QPushButton('STOP');self.stop.setObjectName('stop');self.stop.setEnabled(False);self.stop.clicked.connect(self.stop_worker)
        self.snapshot=QPushButton('Save screenshot');self.snapshot.clicked.connect(self.save_snapshot)
        self.record=QPushButton('Start recording');self.record.setEnabled(False);self.record.clicked.connect(self.toggle_record)
        self.export=QPushButton('Export CSV');self.export.clicked.connect(self.export_csv)
        for item in (self.start,self.pause,self.stop,self.snapshot,self.record,self.export):right.addWidget(item)
        right.addStretch()

    def scan(self):
        self.message.setText('Checking camera indices 0–4; other apps may temporarily lose camera access.')
        QApplication.processEvents()
        available=scan_cameras()
        current=self.source.currentText()
        self.source.clear();self.source.addItems([str(i) for i in available] or ['0'])
        if current.startswith(('http://','https://','rtsp://','rtmp://')):
            self.source.setCurrentText(current)
        self.message.setText(f'Available camera indices: {available}' if available else 'No functioning local camera found; check privacy permissions.')

    def capture_settings(self):
        self.config.source=self.source.currentText().strip()
        self.config.width=self.width.value();self.config.height=self.height.value()
        self.config.camera_fps=self.camera_fps.value()
        self.config.confidence=self.confidence.value();self.config.imgsz=int(self.imgsz.currentText())
        self.config.device=self.device.currentText();self.config.process_every=self.interval.value()
        self.config.trails=self.trails.isChecked();self.config.log_events=self.logs.isChecked()
        self.config.flip=self.flip.currentText()
        self.config.save()

    def start_worker(self):
        if self.worker and self.worker.isRunning():return
        self.capture_settings()
        self.worker=CameraWorker(self.config)
        self.worker.frame_ready.connect(self.render)
        self.worker.status.connect(self.message.setText)
        self.worker.error.connect(self.show_error)
        self.worker.finished.connect(self.finished)
        self.start.setEnabled(False);self.stop.setEnabled(True);self.pause.setEnabled(True);self.record.setEnabled(True)
        self.flip.setEnabled(False)
        self.worker.start()

    def stop_worker(self):
        if self.worker and self.worker.isRunning():
            self.worker.stop();self.stop.setEnabled(False)
            self.message.setText('Stopping camera...')

    def finished(self):
        self.flip.setEnabled(True)
        self.start.setEnabled(True);self.stop.setEnabled(False);self.pause.setEnabled(False);self.record.setEnabled(False)
        self.pause.setText('PAUSE');self.record.setText('Start recording')

    def toggle_pause(self):
        if not self.worker:return
        self.worker.paused=not self.worker.paused
        self.pause.setText('RESUME' if self.worker.paused else 'PAUSE')

    def render(self,image,counts):
        self.image=image
        self.rescale()
        for key,value in counts.items():
            label,title=self.metric_labels[key]
            label.setText(f'{title}\n{value:.1f}' if key=='fps' else f'{title}\n{value}')

    def rescale(self):
        if self.image is not None:
            self.video.setPixmap(QPixmap.fromImage(self.image).scaled(self.video.size(),Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))

    def resizeEvent(self,event):
        super().resizeEvent(event);self.rescale()

    def show_error(self,message):
        self.message.setText(message)
        QMessageBox.warning(self,'Camera tracker',message)

    def save_snapshot(self):
        if self.image is None:
            self.message.setText('Start the camera before saving a screenshot.');return
        path,_=QFileDialog.getSaveFileName(self,'Save screenshot','camera_capture.png','PNG (*.png);;JPEG (*.jpg)')
        if path:
            self.image.save(path)
            self.message.setText(f'Screenshot saved: {path}')

    def toggle_record(self):
        worker=self.worker
        if not worker or not worker.isRunning():return
        if worker.recording:
            worker.recording=False
            self.record.setText('Start recording')
            self.message.setText('Recording stopped; video will be finalised by the camera worker.')
            return
        path,_=QFileDialog.getSaveFileName(self,'Save recording','camera_recording.mp4','MP4 video (*.mp4)')
        if not path:return
        worker.record_path=path;worker.recording=True
        self.record.setText('Stop recording')
        self.message.setText(f'Recording: {path}')

    def export_csv(self):
        if not self.worker:
            self.message.setText('Start tracking first. Enable logging before tracking to record events.');return
        path,_=QFileDialog.getSaveFileName(self,'Export events','tracking_events.csv','CSV (*.csv)')
        if path:
            self.worker.events.export_csv(path)
            self.message.setText(f'Exported {len(self.worker.events.events)} events to {path}')

    def closeEvent(self,event):
        if self.worker and self.worker.isRunning():
            self.worker.stop()
            if not self.worker.wait(5000):
                event.ignore()
                self.message.setText('Camera is still shutting down. Try closing again after it stops.')
                return
        event.accept()


def launch():
    app=QApplication.instance() or QApplication([])
    window=MainWindow();window.show()
    return app.exec()
