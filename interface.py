"""Qt desktop GUI, threaded camera processing, and session controls."""
from __future__ import annotations
import time
from smart_alerts import MultiAlerts, AlertPanel, AlertMedia
from pathlib import Path
import math
import cv2
import numpy as np
from PySide6.QtCore import QThread, Signal, Qt, QTimer
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QLabel, QPushButton,
    QHBoxLayout, QVBoxLayout, QGridLayout, QComboBox, QSpinBox, QDoubleSpinBox,
    QCheckBox, QLineEdit, QFileDialog, QMessageBox, QGroupBox, QScrollArea, QTableWidget, QTableWidgetItem, QHeaderView, QProgressBar, QStackedWidget, QSplitter, QSizePolicy)
from camera import open_camera, scan_cameras
from detector import Detector
from movement import Movement
from analytics import Analytics
from tracker import annotate, VEHICLES
from event_log import EventLog
from settings import Settings
from performance import SystemMonitor, PerformancePanel
from face_analysis import FaceAnalysis, FaceTracks, mask_faces
from face_quality import quality

STYLE = '''
QWidget {background:#0b111b;color:#e5ebf5;font:13px 'Segoe UI';}
QMainWindow {background:#0b111b;}
QGroupBox {border:1px solid #26364a;border-radius:8px;margin-top:16px;padding:12px;font-weight:600;}
QGroupBox::title {subcontrol-origin:margin;left:10px;padding:0 5px;color:#8fb9dc;}
QPushButton {background:#1b2a3d;border:1px solid #30445b;border-radius:6px;padding:8px 12px;font-weight:600;}
QPushButton:hover {background:#29425b;border-color:#4d7ca0;}
QPushButton:disabled {color:#718096;background:#131d2b;}
QPushButton#start {background:#12664e;border-color:#22936f;}
QPushButton#stop {background:#702d3b;border-color:#a34a58;}
QPushButton#nav {text-align:left;padding:10px 12px;background:transparent;border:1px solid transparent;color:#a8bbce;}
QPushButton#nav:checked {background:#19354d;border-color:#315c7b;color:#8bd5ff;}
QPushButton#nav:hover {background:#1b2a3d;}
QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox {background:#121e2e;border:1px solid #30445b;border-radius:5px;padding:6px;}
QLabel#metric {background:#142235;border:1px solid #293c53;border-radius:8px;padding:10px;font-weight:600;color:#c8e5fa;}
QLabel#brand {font-size:19px;font-weight:800;color:#75d5fa;padding:8px;}
QLabel#muted {color:#8196ad;font-size:11px;padding:4px;}
QTableWidget,QPlainTextEdit,QListWidget {background:#101b29;alternate-background-color:#152337;border:1px solid #293c53;gridline-color:#26364a;selection-background-color:#254d6a;}
QHeaderView::section {background:#1b2b40;color:#b9cde1;padding:7px;border:0;border-bottom:1px solid #30445b;}
QScrollArea {border:0;}
QScrollBar:vertical {background:#101b29;width:9px;}
QScrollBar::handle:vertical {background:#344b62;border-radius:4px;min-height:24px;}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {height:0;}
QTabWidget::pane {border:1px solid #293c53;}
QTabBar::tab {background:#142235;padding:9px 13px;color:#9db1c6;}
QTabBar::tab:selected {background:#25425c;color:#e5ebf5;}
QProgressBar {border:1px solid #30445b;border-radius:5px;text-align:center;}
QProgressBar::chunk {background:#2797b8;}
QSplitter::handle {background:#26364a;width:5px;}
'''


class CameraWorker(QThread):
    frame_ready = Signal(QImage, dict)
    error = Signal(str)
    status = Signal(str)

    def __init__(self, config: Settings, video_path=None, speed='1x', output=None):
        super().__init__()
        self.config = config
        self.video_path = video_path
        self.speed = speed
        self.completed = False
        self.auto_extra = 0
        self.analytics_spec = None
        self.units = 'mph'
        self.running = True
        self.paused = False
        self.events = EventLog()
        self.alert_media=( '',False,0)
        self.alert_capture=AlertMedia()
        self.last_frame = None
        self.recording = bool(output)
        self.writer = None
        self.record_path = output

    def stop(self):
        self.running = False

    def run(self):
        capture = None
        try:
            self.status.emit('Loading model; the first run may download weights...')
            detector = None
            applied = None
            self.status.emit('Opening camera...')
            if self.video_path:
                capture = cv2.VideoCapture(self.video_path)
                if not capture.isOpened(): raise RuntimeError('Cannot open video file.')
                source_fps = capture.get(cv2.CAP_PROP_FPS)
                if not math.isfinite(source_fps) or source_fps <= 0: source_fps = 30.0
                raw_total = capture.get(cv2.CAP_PROP_FRAME_COUNT)
                total = int(raw_total) if math.isfinite(raw_total) and raw_total > 0 else 0
            else:
                capture = open_camera(self.config.source, self.config.width, self.config.height, self.config.camera_fps)
                source_fps = self.config.camera_fps
                total = 0
            motion = Movement()
            analytics = Analytics()
            i = 0
            previous = time.perf_counter()
            detections = []
            started = time.monotonic()
            heat = np.zeros((90,160), dtype=np.float32)
            peak = 0
            alert_engine=MultiAlerts()
            alert_origin=time.monotonic()
            moving = 0
            inference_ms = None
            face_detector=None;faces=[];face_error='';face_failed=False
            face_tracks=FaceTracks();face_rows=[];face_active=False;face_counter=0
            self.status.emit('Tracking active')
            while self.running:
                if self.paused:
                    self.msleep(70)
                    previous = time.perf_counter()
                    continue
                tick = time.perf_counter()
                ok, frame = capture.read()
                if not ok:
                    if self.video_path:
                        if i == 0: raise RuntimeError('No decodable frames in video.')
                        self.completed = not total or i >= total
                        break
                    raise RuntimeError('Camera stopped providing frames. Check the source or network connection.')
                # Snapshot orientation and AI state once per frame.
                current = (self.config.flip,self.config.rotation,self.config.ai_enabled)
                changed = current != applied
                if changed:
                    if applied is not None:
                        self.analytics_spec=None
                        self.config.focus_id=None
                        motion=Movement();analytics=Analytics();heat.fill(0)
                        detections=[];moving=0;peak=0
                        self.events=EventLog()
                    detector=Detector(self.config.model,self.config.device) if current[2] else None
                    applied=current
                # Transform before inference so boxes, trails and text stay aligned.
                flip_code = {'Horizontal': 1, 'Vertical': 0, 'Both': -1}.get(current[0])
                if flip_code is not None:
                    frame = cv2.flip(frame, flip_code)
                rotation = {'90':cv2.ROTATE_90_CLOCKWISE,'180':cv2.ROTATE_180,'270':cv2.ROTATE_90_COUNTERCLOCKWISE}.get(current[1])
                if rotation is not None:frame=cv2.rotate(frame,rotation)
                i += 1
                video_time = (i-1)/source_fps if self.video_path else None
                alert_events=[]
                if changed or i == 1 or i % min(9,self.config.process_every+self.auto_extra) == 0:
                    inference_start=time.perf_counter()
                    detections = detector.track(frame, self.config.confidence, self.config.imgsz) if detector else []
                    inference_ms=(time.perf_counter()-inference_start)*1000 if detector else None
                    expired = motion.update(detections, now=video_time)
                    analytics.update(detections, video_time if video_time is not None else tick, frame.shape, self.analytics_spec)
                    if changed:alert_engine=MultiAlerts()
                    alert_events=alert_engine.update(detections,analytics.alert_events,video_time if video_time is not None else time.monotonic()-alert_origin,getattr(self,'alert_rules',()))
                    moving = sum(o['direction'] != 'Stationary' for o in detections)
                    peak = max(peak,len(detections))
                    fh,fw = frame.shape[:2]
                    if self.config.heatmap:
                        for o in detections:
                            if o['direction'] == 'Stationary': continue
                            x1,y1,x2,y2 = o['bbox']
                            x = min(159,max(0,int((x1+x2)*80/fw)))
                            y = min(89,max(0,int((y1+y2)*45/fh)))
                            heat[y,x] += 1
                    self.events.update(detections, expired, self.config.log_events)
                category = self.config.category
                visible = [o for o in detections if category == 'All' or (category == 'People' and o['class'] == 'person') or (category == 'Vehicles' and o['class'] in VEHICLES) or (category == 'Animals' and o['class'] in {'bird','cat','dog','horse','sheep','cow','elephant','bear','zebra','giraffe'})]
                base = frame.copy()
                if self.config.heatmap and heat.max() > 0:
                    density = cv2.GaussianBlur(heat,(9,9),0)
                    density = cv2.resize(density,(frame.shape[1],frame.shape[0]))
                    intensity = density / max(float(density.max()),1e-6)
                    colors = cv2.applyColorMap((intensity*255).astype(np.uint8),cv2.COLORMAP_JET)
                    alpha = (intensity*0.65)[...,None]
                    base = (base*(1-alpha)+colors*alpha).astype(np.uint8)
                analytics.draw(base)
                for obj in visible:
                    obj['speed_unit']=self.units
                drawn = annotate(base, visible, self.config.trails, self.config.focus_id, self.config.box_width, self.config.labels, self.config.palette)
                face_ms=None;quality_rows=[]
                privacy=self.config.face_privacy if not getattr(self,'disable_faces',False) else 'Normal'
                if changed and face_active:
                    face_tracks=FaceTracks();self.config.face_focus=None
                if (self.config.face_enabled or privacy!='Normal') and not getattr(self,'disable_faces',False):
                    face_active=True
                    if not face_failed:
                        try:
                            if face_detector is None:face_detector=FaceAnalysis()
                            face_counter+=1
                            interval=1 if privacy!='Normal' else max(1,min(5,int(self.config.face_interval)+getattr(self,'face_auto_extra',0)))
                            if changed or not faces or face_counter%interval==0 or privacy!='Normal':
                                started=time.perf_counter()
                                faces=face_detector.detect(frame,self.config.face_confidence,640 if privacy!='Normal' else int(self.config.face_resolution))
                                face_ms=(time.perf_counter()-started)*1000
                                face_rows=face_tracks.update(faces,video_time if video_time is not None else tick)
                                if self.config.face_quality and privacy=='Normal':quality_rows=[(t['id'],*quality(frame,face)) for t,face in zip(face_rows,faces)]
                            mask_faces(drawn,faces,privacy,self.config.face_strength,self.config.face_padding)
                            face_detector.draw(drawn,faces,self.config.face_landmarks and privacy=='Normal',face_rows,self.config.face_ids,self.config.face_trails,self.config.face_focus)
                        except Exception as exc:
                            face_failed=True;faces=[];face_rows=[];face_error=str(exc)
                else:
                    faces=[];face_rows=[];face_failed=False;face_error=''
                    if face_active:face_tracks=FaceTracks();self.config.face_focus=None;face_active=False
                if privacy!='Normal' and face_failed:
                    drawn[:]=0
                    cv2.putText(drawn,'Privacy detection unavailable',(15,35),cv2.FONT_HERSHEY_SIMPLEX,.7,(255,255,255),2)
                now = time.perf_counter()
                fps = 1/max(now-previous, 1e-6)
                previous = now
                h,w,_ = drawn.shape
                if self.recording and self.writer is not None and getattr(self,'writer_size',None)!=(w,h):
                    self.writer.release();self.writer=None;self.recording=False;self.record_path=None
                    self.status.emit('Recording ended: frame dimensions changed. Start a new recording.')
                if self.recording and self.writer is None and self.record_path:
                    codec = cv2.VideoWriter_fourcc(*'mp4v')
                    self.writer = cv2.VideoWriter(self.record_path, codec, float(source_fps), (w, h))
                    self.writer_size=(w,h)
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
                try:self.alert_capture.update(drawn,alert_events,self.alert_media,source_fps)
                except (OSError,cv2.error) as exc:
                    self.alert_capture.close();self.alert_media=('',False,0);alert_events.append((time.monotonic()-alert_origin,'Media error: '+str(exc)))
                self.last_frame = drawn.copy()
                rgb = cv2.cvtColor(drawn, cv2.COLOR_BGR2RGB)
                qimg = QImage(rgb.data,w,h,3*w,QImage.Format.Format_RGB888).copy()
                self.frame_ready.emit(qimg, {
                    'alert_events':alert_events,'analytics_summary': analytics.summary(), 'inference_ms': inference_ms, 'faces':len(faces), 'face_ms':face_ms, 'face_quality_rows':quality_rows, 'face_error':face_error, 'face_stats':(face_tracks.total,face_tracks.peak,[(t['id'],t['confidence'],t['duration']) for t in face_rows]),
                    'position': i/source_fps if self.video_path else 0, 'total_seconds': total/source_fps if total else 0,
                    'fps': fps, 'objects':len(visible), 'rows': [dict(o) for o in visible], 'elapsed': time.monotonic()-started, 'moving': moving, 'peak': peak, 'stationary': len(detections)-moving,
                    'people':sum(o['class']=='person' for o in detections),
                    'vehicles':sum(o['class'] in VEHICLES for o in detections),
                    'unique':self.events.total, 'events':len(self.events.events),
                })
                if self.video_path and self.speed != 'Fast':
                    delay = 1/(source_fps*float(self.speed.rstrip('x'))) - (time.perf_counter()-tick)
                    if delay > 0: self.msleep(int(delay*1000))
        except Exception as exc:
            self.error.emit(f'{type(exc).__name__}: {exc}')
        finally:
            self.alert_capture.close()
            if capture is not None:
                capture.release()
            if self.writer is not None:
                self.writer.release()
                self.writer = None
            self.status.emit('Video analysis complete' if self.completed else 'Stopped')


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
        nav=QWidget();nav.setFixedWidth(150);nav_layout=QVBoxLayout(nav);nav_layout.setContentsMargins(0,0,0,0);layout.addWidget(nav)
        brand=QLabel('AI CAMERA');brand.setObjectName('brand');nav_layout.addWidget(brand)
        version=QLabel('WORKSPACE  /  0.9.0');version.setObjectName('muted');nav_layout.addWidget(version)
        splitter=QSplitter(Qt.Orientation.Horizontal);layout.addWidget(splitter,1)
        center=QWidget();left=QVBoxLayout(center);left.setContentsMargins(0,0,0,0);splitter.addWidget(center)
        header = QLabel('LIVE WORKSPACE  /  OBJECT TRACKING')
        header.setStyleSheet('font-size:20px;font-weight:800;color:#6ee7c0;padding:7px;')
        left.addWidget(header)
        left.addWidget(SystemMonitor())
        self.performance=PerformancePanel(lambda:getattr(self,'worker',None));left.addWidget(self.performance)
        history=QPushButton('Performance & history');history.clicked.connect(self.performance.open);left.addWidget(history)
        self.inference_label=QLabel('Inference: —');left.addWidget(self.inference_label)
        self.video = QLabel('Select a camera and press START TRACKING')
        self.video.mousePressEvent=self.pick_point
        self.pick_points=[];self.pick_mode=None
        self.video.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.video.setMinimumSize(320,240)
        self.video.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Expanding)
        self.video.setStyleSheet('background:#050910;border:1px solid #273244;border-radius:11px;color:#718198;font-size:16px;')
        left.addWidget(self.video,1)
        metrics = QGridLayout()
        self.metric_labels = {}
        for index,(key,title) in enumerate([('fps','FPS'),('objects','LIVE OBJECTS'),('people','PEOPLE'),('vehicles','VEHICLES'),('unique','UNIQUE TRACKS'),('events','LOG EVENTS')]):
            lbl = QLabel(f'{title}\n—');lbl.setObjectName('metric');lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            metrics.addWidget(lbl,index//3,index%3);self.metric_labels[key]=(lbl,title)
        left.addLayout(metrics)
        self.table = QTableWidget(0,5)
        self.table.setHorizontalHeaderLabels(['ID','Object','Confidence','Direction','Visible'])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setMaximumHeight(155)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.cellClicked.connect(self.focus_row)
        left.addWidget(self.table)
        self.session = QLabel('Session: 00:00')
        left.addWidget(self.session)
        self.progress = QProgressBar();self.progress.setRange(0,1000);self.progress.hide();left.addWidget(self.progress)
        self.position = QLabel('');left.addWidget(self.position)
        self.analytics = QLabel('Moving: 0 | Stationary: 0 | Peak objects: 0')
        left.addWidget(self.analytics)
        self.zone_summary=QLabel('');left.addWidget(self.zone_summary)
        self.message = QLabel('Ready — recordings and event logging are disabled by default.')
        self.message.setWordWrap(True)
        left.addWidget(self.message)
        panel=QWidget();right=QVBoxLayout(panel);right.setContentsMargins(4,0,4,0)
        panel_title=QLabel('CAMERA SETTINGS');panel_title.setObjectName('brand');right.addWidget(panel_title)
        pages=QStackedWidget();right.addWidget(pages,1)
        splitter.addWidget(panel);splitter.setStretchFactor(0,3);splitter.setStretchFactor(1,1);splitter.setSizes([850,340])
        panel.setMinimumWidth(280)
        nav_buttons=[]
        def select_page(index):
            pages.setCurrentIndex(index);panel.show()
            for i,b in enumerate(nav_buttons):b.setChecked(i==index)
        def add_page(title,widget):
            page=QWidget();column=QVBoxLayout(page);column.setContentsMargins(0,0,0,0);column.addWidget(widget);column.addStretch()
            scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setWidget(page);index=pages.addWidget(scroll)
            b=QPushButton(title);b.setObjectName('nav');b.setCheckable(True);b.clicked.connect(lambda checked=False,i=index:select_page(i));nav_buttons.append(b);nav_layout.addWidget(b)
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
        self.flip.setToolTip('Changes live; resets tracking and calibration.')
        grid.addWidget(QLabel('Flip video'),6,0);grid.addWidget(self.flip,6,1)
        self.mode=QComboBox();self.mode.addItems(['Live camera','Video file'])
        self.file=QLineEdit();self.file.setReadOnly(True)
        self.browse=QPushButton('Import video');self.browse.clicked.connect(self.choose_video)
        self.speed=QComboBox();self.speed.addItems(['0.5x','1x','2x','4x','Fast']);self.speed.setCurrentText('1x')
        self.export_video=QCheckBox('Export annotated video from start')
        grid.addWidget(QLabel('Input mode'),7,0);grid.addWidget(self.mode,7,1)
        grid.addWidget(self.file,8,0,1,2);grid.addWidget(self.browse,9,0,1,2)
        grid.addWidget(QLabel('Playback speed'),10,0);grid.addWidget(self.speed,10,1)
        grid.addWidget(self.export_video,11,0,1,2)
        self.rotation=QComboBox();self.rotation.addItems(['0','90','180','270']);self.rotation.setCurrentText(self.config.rotation)
        grid.addWidget(QLabel('Rotation (degrees)'),12,0);grid.addWidget(self.rotation,12,1)
        self.mode.currentTextChanged.connect(self.mode_changed)
        self.mode_changed()
        add_page('Camera / Video',group)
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
        self.category=QComboBox();self.category.addItems(['All','People','Vehicles','Animals']);self.category.setCurrentText(self.config.category)
        self.labels=QCheckBox('Show labels');self.labels.setChecked(self.config.labels)
        self.thickness=QSpinBox();self.thickness.setRange(1,6);self.thickness.setValue(self.config.box_width)
        self.preset=QComboBox();self.preset.addItems(['Custom','Lightweight','Balanced','High accuracy'])
        self.preset.currentTextChanged.connect(self.apply_preset)
        form.addWidget(QLabel('Object filter'),6,0);form.addWidget(self.category,6,1)
        form.addWidget(self.labels,7,0,1,2)
        form.addWidget(QLabel('Box thickness'),8,0);form.addWidget(self.thickness,8,1)
        form.addWidget(QLabel('Preset'),9,0);form.addWidget(self.preset,9,1)
        for widget,signal in [(self.category,self.category.currentTextChanged),(self.labels,self.labels.toggled),(self.thickness,self.thickness.valueChanged),(self.confidence,self.confidence.valueChanged),(self.imgsz,self.imgsz.currentTextChanged),(self.interval,self.interval.valueChanged),(self.trails,self.trails.toggled)]:
            signal.connect(self.live_settings)
        self.heatmap=QCheckBox('Show movement heatmap');self.heatmap.setChecked(self.config.heatmap)
        self.heatmap.toggled.connect(self.live_settings)
        self.palette=QComboBox();self.palette.addItems(['Default','Cyan','Green','Magenta']);self.palette.setCurrentText(self.config.palette)
        self.palette.currentTextChanged.connect(self.live_settings)
        form.addWidget(self.heatmap,10,0,1,2)
        form.addWidget(QLabel('Box colour'),11,0);form.addWidget(self.palette,11,1)
        self.ai_enabled=QCheckBox('AI detection');self.ai_enabled.setChecked(self.config.ai_enabled);form.addWidget(self.ai_enabled,12,0,1,2)
        for signal in (self.flip.currentTextChanged,self.rotation.currentTextChanged,self.ai_enabled.toggled,self.logs.toggled):signal.connect(self.live_settings)
        add_page('Detection',detection)
        face=QGroupBox('Face Analysis');face_layout=QVBoxLayout(face)
        self.face_enabled=QCheckBox('Enable face detection');self.face_enabled.setChecked(self.config.face_enabled);face_layout.addWidget(self.face_enabled)
        self.face_confidence=QDoubleSpinBox();self.face_confidence.setRange(.30,.95);self.face_confidence.setSingleStep(.05);self.face_confidence.setValue(self.config.face_confidence);face_layout.addWidget(QLabel('Face confidence'));face_layout.addWidget(self.face_confidence)
        self.face_landmarks=QCheckBox('Show facial landmarks');self.face_landmarks.setChecked(self.config.face_landmarks);face_layout.addWidget(self.face_landmarks)
        self.face_ids=QCheckBox('Show temporary face IDs');self.face_ids.setChecked(self.config.face_ids);face_layout.addWidget(self.face_ids)
        self.face_trails=QCheckBox('Show face movement trails');self.face_trails.setChecked(self.config.face_trails);face_layout.addWidget(self.face_trails)
        self.face_table=QTableWidget(0,3);self.face_table.setHorizontalHeaderLabels(['ID','Confidence','Visible span']);self.face_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers);self.face_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch);self.face_table.setMinimumHeight(110);face_layout.addWidget(self.face_table)
        self.face_table.cellClicked.connect(self.focus_face)
        clear_face=QPushButton('Clear face focus');clear_face.clicked.connect(lambda:setattr(self.config,'face_focus',None));face_layout.addWidget(clear_face)
        self.face_ids.toggled.connect(self.face_settings);self.face_trails.toggled.connect(self.face_settings)
        self.face_privacy=QComboBox();self.face_privacy.addItems(['Normal','Blur','Pixelate','Blackout']);self.face_privacy.setCurrentText(self.config.face_privacy);face_layout.addWidget(QLabel('Privacy mode'));face_layout.addWidget(self.face_privacy)
        self.face_strength=QSpinBox();self.face_strength.setRange(10,100);self.face_strength.setValue(self.config.face_strength);self.face_strength.setSuffix('%');face_layout.addWidget(QLabel('Mask strength'));face_layout.addWidget(self.face_strength)
        self.face_padding=QSpinBox();self.face_padding.setRange(0,100);self.face_padding.setValue(self.config.face_padding);self.face_padding.setSuffix('%');face_layout.addWidget(QLabel('Extra coverage per side'));face_layout.addWidget(self.face_padding)
        warning=QLabel('Privacy modes force face detection on. Missed faces may remain visible. Review exports before sharing.');warning.setWordWrap(True);face_layout.addWidget(warning)
        for signal in (self.face_privacy.currentTextChanged,self.face_strength.valueChanged,self.face_padding.valueChanged):signal.connect(self.face_settings)
        self.face_quality=QCheckBox('Image quality analysis');self.face_quality.setChecked(self.config.face_quality);face_layout.addWidget(self.face_quality)
        self.face_resolution=QComboBox();self.face_resolution.addItems(['320','480','640']);self.face_resolution.setCurrentText(self.config.face_resolution);face_layout.addWidget(QLabel('Face input longest side'));face_layout.addWidget(self.face_resolution)
        self.face_interval=QComboBox();self.face_interval.addItems(['1','2','3','5']);self.face_interval.setCurrentText(self.config.face_interval);face_layout.addWidget(QLabel('Face detection every N frames'));face_layout.addWidget(self.face_interval)
        self.face_quality_status=QLabel('Quality: off');self.face_quality_status.setWordWrap(True);face_layout.addWidget(self.face_quality_status)
        for signal in (self.face_quality.toggled,self.face_resolution.currentTextChanged,self.face_interval.currentTextChanged):signal.connect(self.face_settings)
        self.face_status=QLabel('Faces: off');self.face_status.setWordWrap(True);face_layout.addWidget(self.face_status)
        for signal in (self.face_enabled.toggled,self.face_confidence.valueChanged,self.face_landmarks.toggled):signal.connect(self.face_settings)
        add_page('Face analysis',face)
        geo=QGroupBox('SPATIAL ANALYTICS');g=QVBoxLayout(geo)
        self.geo_mode=QComboBox();self.geo_mode.addItems(['Calibration','Crossing line','Detection zone']);g.addWidget(self.geo_mode)
        self.real_width=QDoubleSpinBox();self.real_width.setRange(0.1,1000);self.real_width.setValue(2);self.real_width.setSuffix(' m width');g.addWidget(self.real_width)
        self.real_height=QDoubleSpinBox();self.real_height.setRange(0.1,1000);self.real_height.setValue(2);self.real_height.setSuffix(' m depth');g.addWidget(self.real_height)
        self.units=QComboBox();self.units.addItems(['mph','km/h','m/s']);self.units.currentTextChanged.connect(self.change_units);g.addWidget(self.units)
        pick=QPushButton('Draw / calibrate on feed');pick.clicked.connect(self.begin_pick);g.addWidget(pick)
        clear_geo=QPushButton('Clear spatial analytics');clear_geo.clicked.connect(self.clear_geo);g.addWidget(clear_geo)
        add_page('Spatial analytics',geo)
        self.alert_panel=AlertPanel(lambda:self.worker);nav_layout.addWidget(self.alert_panel)
        perf_nav=QPushButton('Performance');perf_nav.setObjectName('nav');perf_nav.clicked.connect(self.performance.open);nav_layout.addWidget(perf_nav)
        hide=QPushButton('Toggle settings');hide.setObjectName('nav');hide.clicked.connect(lambda:panel.setVisible(not panel.isVisible()));nav_layout.addWidget(hide)
        clear=QPushButton('Clear focus');clear.clicked.connect(self.clear_focus);right.addWidget(clear)
        full=QPushButton('Toggle fullscreen');full.clicked.connect(self.toggle_fullscreen);right.addWidget(full)
        self.start=QPushButton('START TRACKING');self.start.setObjectName('start');self.start.clicked.connect(self.start_worker)
        self.pause=QPushButton('PAUSE');self.pause.setEnabled(False);self.pause.clicked.connect(self.toggle_pause)
        self.stop=QPushButton('STOP');self.stop.setObjectName('stop');self.stop.setEnabled(False);self.stop.clicked.connect(self.stop_worker)
        self.snapshot=QPushButton('Save screenshot');self.snapshot.clicked.connect(self.save_snapshot)
        self.record=QPushButton('Start recording');self.record.setEnabled(False);self.record.clicked.connect(self.toggle_record)
        self.export=QPushButton('Export CSV');self.export.clicked.connect(self.export_csv)
        controls=QHBoxLayout()
        for item in (self.start,self.pause,self.stop):controls.addWidget(item)
        left.addLayout(controls)
        actions=QHBoxLayout()
        for item in (self.snapshot,self.record,self.export):actions.addWidget(item)
        left.addLayout(actions)
        multi=QPushButton('Multi-camera');multi.setObjectName('nav');multi.clicked.connect(self.open_multi);nav_layout.addWidget(multi)
        nav_layout.addStretch();select_page(0)

    def open_multi(self):
        from multicam import MultiWindow
        if not getattr(self,'multi_window',None):self.multi_window=MultiWindow()
        self.multi_window.show();self.multi_window.raise_()

    def change_units(self,value):
        if self.worker:self.worker.units=value

    def clear_geo(self):
        self.pick_mode=None;self.pick_points=[]
        if self.worker:self.worker.analytics_spec=None

    def begin_pick(self):
        if not self.worker or not self.worker.isRunning() or self.image is None:return
        self.pick_mode=self.geo_mode.currentText();self.pick_points=[]
        self.message.setText('Click two endpoints' if self.pick_mode=='Crossing line' else 'Click four corners in order: top-left, top-right, bottom-right, bottom-left')

    def pick_point(self,event):
        if not self.pick_mode or not self.worker or not self.worker.isRunning() or self.image is None:return
        pix=self.video.pixmap()
        if pix is None or pix.isNull():return
        x=(event.position().x()-(self.video.width()-pix.width())/2)/pix.width()
        y=(event.position().y()-(self.video.height()-pix.height())/2)/pix.height()
        if not (0<=x<=1 and 0<=y<=1):return
        self.pick_points.append((x,y))
        needed=2 if self.pick_mode=='Crossing line' else 4
        self.message.setText(f'Points selected: {len(self.pick_points)}/{needed}')
        if len(self.pick_points)==needed:
            pts=np.float32(self.pick_points)
            valid=(np.linalg.norm(pts[1]-pts[0])>0.01) if needed==2 else (cv2.isContourConvex(pts) and abs(cv2.contourArea(pts))>0.0001)
            if valid:
                self.worker.analytics_spec=(self.pick_mode,tuple(self.pick_points),self.real_width.value(),self.real_height.value())
                self.message.setText('Spatial analytics active; counters reset.')
            else:self.message.setText('Invalid points; draw again.')
            self.pick_mode=None;self.pick_points=[]

    def mode_changed(self,*args):
        video=self.mode.currentText()=='Video file'
        for widget in (self.file,self.browse,self.speed,self.export_video):widget.setEnabled(video)

    def choose_video(self):
        path,_=QFileDialog.getOpenFileName(self,'Import video','','Video (*.mp4 *.avi *.mov *.mkv);;All files (*)')
        if path:self.file.setText(path);self.mode.setCurrentText('Video file')

    def focus_face(self,row,column):
        item=self.face_table.item(row,0)
        if item:self.config.face_focus=int(item.text())

    def face_settings(self,*args):
        self.config.face_quality=self.face_quality.isChecked();self.config.face_resolution=self.face_resolution.currentText();self.config.face_interval=self.face_interval.currentText()
        self.config.face_privacy=self.face_privacy.currentText();self.config.face_strength=self.face_strength.value();self.config.face_padding=self.face_padding.value()
        self.config.face_ids=self.face_ids.isChecked();self.config.face_trails=self.face_trails.isChecked()
        self.config.face_enabled=self.face_enabled.isChecked();self.config.face_confidence=self.face_confidence.value();self.config.face_landmarks=self.face_landmarks.isChecked()

    def live_settings(self,*args):
        old=(self.config.flip,self.config.rotation,self.config.ai_enabled)
        self.config.flip=self.flip.currentText();self.config.rotation=self.rotation.currentText();self.config.ai_enabled=self.ai_enabled.isChecked()
        self.config.log_events=self.logs.isChecked()
        if old!=(self.config.flip,self.config.rotation,self.config.ai_enabled):
            self.pick_mode=None;self.pick_points=[]
        self.config.heatmap=self.heatmap.isChecked()
        self.config.palette=self.palette.currentText()
        self.config.category=self.category.currentText()
        self.config.labels=self.labels.isChecked()
        self.config.box_width=self.thickness.value()
        self.config.confidence=self.confidence.value()
        self.config.imgsz=int(self.imgsz.currentText())
        self.config.process_every=self.interval.value()
        self.config.trails=self.trails.isChecked()

    def apply_preset(self,name):
        values={'Lightweight':('320',3),'Balanced':('416',1),'High accuracy':('640',1)}.get(name)
        if values:
            self.imgsz.setCurrentText(values[0]);self.interval.setValue(values[1])

    def focus_row(self,row,column):
        item=self.table.item(row,0)
        if item:self.config.focus_id=int(item.text())

    def clear_focus(self):
        self.config.focus_id=None

    def toggle_fullscreen(self):
        self.showNormal() if self.isFullScreen() else self.showFullScreen()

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
        self.live_settings()
        self.config.focus_id = None
        self.config.save()

    def start_worker(self):
        if self.worker and self.worker.isRunning():return
        self.capture_settings()
        video=self.file.text() if self.mode.currentText()=='Video file' else None
        if self.mode.currentText()=='Video file' and not video:
            self.message.setText('Import a video first.');return
        output=None
        if video and self.export_video.isChecked():
            output,_=QFileDialog.getSaveFileName(self,'Export annotated video','annotated.mp4','MP4 (*.mp4)')
            if not output:return
            if Path(output).resolve()==Path(video).resolve():
                self.message.setText('Choose a different output file.');return
        self.progress.setVisible(bool(video));self.progress.setValue(0);self.position.clear()
        self.worker=CameraWorker(self.config,video,self.speed.currentText(),output)
        self.alert_panel.reset();self.alert_panel.apply(self.worker)
        self.pick_mode=None;self.pick_points=[];self.worker.units=self.units.currentText()
        for widget in (self.mode,self.file,self.browse,self.speed,self.export_video):widget.setEnabled(False)
        self.worker.frame_ready.connect(self.render)
        self.worker.status.connect(self.message.setText)
        self.worker.error.connect(self.show_error)
        self.worker.finished.connect(self.finished)
        self.start.setEnabled(False);self.stop.setEnabled(True);self.pause.setEnabled(True);self.record.setEnabled(True)
        for widget in (self.source,self.width,self.height,self.camera_fps,self.device):widget.setEnabled(False)
        self.worker.start()

    def stop_worker(self):
        if self.worker and self.worker.isRunning():
            self.worker.stop();self.stop.setEnabled(False)
            self.message.setText('Stopping camera...')

    def finished(self):
        self.inference_label.setText('Inference: —')
        for widget in (self.source,self.width,self.height,self.camera_fps,self.device):widget.setEnabled(True)
        self.mode.setEnabled(True);self.mode_changed()
        self.start.setEnabled(True);self.stop.setEnabled(False);self.pause.setEnabled(False);self.record.setEnabled(False)
        self.pause.setText('PAUSE');self.record.setText('Start recording')

    def toggle_pause(self):
        if not self.worker:return
        self.worker.paused=not self.worker.paused
        self.pause.setText('RESUME' if self.worker.paused else 'PAUSE')

    def render(self,image,counts):
        self.performance.update_counts(counts)
        self.alert_panel.receive(counts.pop('alert_events',[]))
        face_ms=counts.pop('face_ms',None);quality_rows=counts.pop('face_quality_rows',[])
        if face_ms is not None:self.face_quality_status.setText(f'YuNet {face_ms:.1f} ms | '+(' | '.join(f'#{i}: {o}/100 (Sharp {a}, Light {b}, Size {c}, Alignment {d})' for i,o,a,b,c,d in quality_rows) or 'Quality: no sample'))
        elif not self.config.face_enabled or self.config.face_privacy!='Normal':self.face_quality_status.setText('Quality: off')
        faces=counts.pop('faces',0);error=counts.pop('face_error','')
        total,peak,rows=counts.pop('face_stats',(0,0,[]))
        self.face_status.setText('Face detection error: '+error if error else f'Faces: {faces} | Tracks: {total} | Peak: {peak}' if self.config.face_enabled or self.config.face_privacy!='Normal' else 'Faces: off')
        self.face_table.setRowCount(len(rows))
        for row,(ident,confidence,duration) in enumerate(rows):
            for col,value in enumerate((str(ident),f'{confidence:.0%}',f'{duration:.1f}s')):
                self.face_table.setItem(row,col,QTableWidgetItem(value))
        self.zone_summary.setText(counts.pop('analytics_summary',''))
        ms=counts.pop('inference_ms',None)
        self.inference_label.setText(f'Last AI tracking call: {ms:.1f} ms' if ms is not None else 'AI tracking: off / waiting')
        if self.worker and not self.worker.recording:self.record.setText('Start recording')
        pos=counts.pop('position',0);total=counts.pop('total_seconds',0)
        if self.worker and self.worker.video_path:
            self.progress.setRange(0,1000 if total else 0)
            if total:self.progress.setValue(min(1000,int(pos/total*1000)))
            self.position.setText(f'Video: {pos:.1f}s / {total:.1f}s' if total else f'Video: {pos:.1f}s')
        self.image=image
        self.rescale()
        self.analytics.setText(f"Moving: {counts.pop('moving',0)} | Stationary: {counts.pop('stationary',0)} | Peak objects: {counts.pop('peak',0)}")
        rows=counts.pop('rows',[])
        elapsed=int(counts.pop('elapsed',0))
        self.session.setText(f'Session: {elapsed//60:02d}:{elapsed%60:02d}')
        self.table.setRowCount(len(rows))
        for row,obj in enumerate(rows):
            for col,value in enumerate([obj['id'],obj['class'],f"{obj['confidence']:.0%}",obj['direction'],f"{obj['duration']:.1f}s"]):
                self.table.setItem(row,col,QTableWidgetItem(str(value)))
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
        if worker.video_path and Path(path).resolve()==Path(worker.video_path).resolve():
            self.message.setText('Choose a different output file.');return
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
        if getattr(self,'multi_window',None) and not self.multi_window.close():event.ignore();return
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
