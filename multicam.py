"""Independent camera workspaces with local profiles."""
import json
import cv2
import numpy as np
from pathlib import Path
from PySide6.QtCore import Qt,QTimer,Signal
from PySide6.QtWidgets import QMainWindow,QWidget,QGridLayout,QVBoxLayout,QHBoxLayout,QPushButton,QLabel,QLineEdit,QComboBox,QCheckBox,QFileDialog,QDialog,QFormLayout,QSpinBox,QDoubleSpinBox,QDialogButtonBox,QTabWidget,QTableWidget,QTableWidgetItem,QHeaderView,QSizePolicy,QScrollArea
from interface import CameraWorker,STYLE
from settings import Settings
from smart_alerts import AlertPanel, dashboard
from performance import SystemMonitor, PerformancePanel

PROFILE=Path.home()/'.ai_camera_tracker'/'cameras.json'

class Tile(QWidget):
    enlarge=Signal(int)
    def __init__(self,index,profile):
        super().__init__()
        self.index=index
        self.options=dict(flip='Off',rotation='0',resolution='1280x720',fps=30,confidence=0.35,category='All',palette='Default',trails=True,labels=True,ai_enabled=True,zoom='1x',face_enabled=False,face_confidence=.75,face_landmarks=False,face_ids=True,face_trails=False,face_privacy='Normal',face_strength=80,face_padding=30,face_quality=False,face_resolution='640',face_interval='1')
        self.options.update({k:v for k,v in profile.get('options',{}).items() if k in self.options} if isinstance(profile.get('options'),dict) else {})
        self.geometry=profile.get('geometry');self.pick_mode=None;self.points=[];self.geometry_key=profile.get('geometry_key');self.units=profile.get('units','mph')
        self.worker=None;self.image=None;self.count=0;self.wanted=False;self.face_count=0;self.face_rows=[]
        self.setStyleSheet(STYLE)
        layout=QVBoxLayout(self)
        self.name=QLineEdit(profile.get('name',f'Camera {index+1}'))
        self.source=QLineEdit(profile.get('source',str(index)))
        self.source.setPlaceholderText('USB index or stream URL')
        self.preset=QComboBox();self.preset.addItems(['Lightweight','Balanced','High accuracy']);self.preset.setCurrentText(profile.get('preset','Lightweight'))
        self.heat=QCheckBox('Heatmap');self.heat.setChecked(profile.get('heat',False))
        self.retry=QCheckBox('Reconnect network stream');self.retry.setChecked(profile.get('retry',False))
        for w in (self.name,self.source,self.preset,self.heat,self.retry):
            w.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
            w.setMinimumHeight(w.sizeHint().height())
            layout.addWidget(w)
        self.feed=QLabel('Offline');self.feed.setAlignment(Qt.AlignmentFlag.AlignCenter);self.feed.setMinimumSize(160,100);self.feed.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Ignored);layout.addWidget(self.feed,1)
        self.feed.mouseDoubleClickEvent=lambda event:self.enlarge.emit(self.index) if not self.pick_mode else None
        self.feed.mousePressEvent=self.pick_point
        self.status=QLabel('Offline');layout.addWidget(self.status)
        self.spatial=QLabel('Spatial analytics off');self.spatial.setWordWrap(True);layout.addWidget(self.spatial)
        self.performance=PerformancePanel(lambda:self.worker);layout.addWidget(self.performance)
        self.stats=QLabel('No active statistics');self.stats.setWordWrap(True);layout.addWidget(self.stats)
        self.alert_panel=AlertPanel(lambda:self.worker,profile.get('alerts'));layout.addWidget(self.alert_panel)
        self.face_status=QLabel('Faces: off');self.face_status.setWordWrap(True);layout.addWidget(self.face_status)
        row=QHBoxLayout();layout.addLayout(row)
        self.go=QPushButton('Start');self.go.clicked.connect(self.start)
        self.pause=QPushButton('Pause');self.pause.clicked.connect(self.toggle_pause)
        self.stop=QPushButton('Stop');self.stop.clicked.connect(self.stop_feed)
        self.record=QPushButton('Record');self.record.clicked.connect(self.toggle_record)
        for w in (self.go,self.pause,self.stop,self.record):row.addWidget(w)
        extras=QHBoxLayout();layout.addLayout(extras)
        self.settings_button=QPushButton('Settings');self.settings_button.clicked.connect(self.edit_settings);extras.addWidget(self.settings_button)
        snap=QPushButton('Screenshot');snap.clicked.connect(self.snapshot);extras.addWidget(snap)
        expand=QPushButton('Enlarge');expand.clicked.connect(lambda:self.enlarge.emit(self.index));extras.addWidget(expand)
        history=QPushButton('History');history.clicked.connect(self.performance.open);extras.addWidget(history)
        self.timer=QTimer(self);self.timer.setSingleShot(True);self.timer.timeout.connect(self.start)
        self.controls(False)
        self.heat.toggled.connect(self.apply_live);self.preset.currentTextChanged.connect(self.apply_live)
    def profile(self):
        return dict(name=self.name.text(),source=self.source.text(),preset=self.preset.currentText(),heat=self.heat.isChecked(),retry=self.retry.isChecked(),options=dict(self.options),geometry=self.geometry,geometry_key=self.geometry_key,units=self.units,alerts=self.alert_panel.profile())
    def edit_settings(self):
        dialog=QDialog(self);dialog.setWindowTitle('Camera settings — live on OK');outer=QVBoxLayout(dialog);tabs=QTabWidget();outer.addWidget(tabs)
        forms={}
        for name in ('Camera','Detection','Analytics','Face Analysis','Performance'):
            page=QWidget();forms[name]=QFormLayout(page);tabs.addTab(page,name)
        form=forms['Camera']
        fields={}
        for key,label,values in [('flip','Flip',['Off','Horizontal','Vertical','Both']),('rotation','Rotation (degrees)',['0','90','180','270']),('resolution','Requested resolution',['640x480','1280x720','1920x1080']),('category','Object filter',['All','People','Vehicles','Animals']),('palette','Box colour',['Default','Cyan','Green','Magenta']),('zoom','Display zoom',['1x','1.5x','2x','3x'])]:
            w=QComboBox();w.addItems(values);w.setCurrentText(str(self.options[key]));fields[key]=w;forms['Detection' if key in ('category','palette') else 'Camera'].addRow(label,w)
            if key=='resolution' and self.worker and self.worker.isRunning():w.setEnabled(False)
        fps=QSpinBox();fps.setRange(5,120);fps.setValue(int(self.options['fps']));forms['Camera'].addRow('Requested FPS',fps)
        if self.worker and self.worker.isRunning():fps.setEnabled(False)
        form.addRow(QLabel('Resolution and capture FPS require a stopped feed.'))
        conf=QDoubleSpinBox();conf.setRange(0.1,0.95);conf.setSingleStep(0.05);conf.setValue(float(self.options['confidence']));forms['Detection'].addRow('Confidence',conf)
        checks={}
        for key,label in [('trails','Movement trails'),('labels','Labels'),('ai_enabled','AI detection')]:
            w=QCheckBox();w.setChecked(bool(self.options[key]));checks[key]=w;forms['Detection'].addRow(label,w)
        ff=forms['Face Analysis']
        for key,label in [('face_enabled','Enable face detection'),('face_landmarks','Facial landmarks'),('face_ids','Temporary IDs'),('face_trails','Movement trails'),('face_quality','Image quality analysis')]:
            w=QCheckBox();w.setChecked(bool(self.options[key]));checks[key]=w;ff.addRow(label,w)
        privacy=QComboBox();privacy.addItems(['Normal','Blur','Pixelate','Blackout']);privacy.setCurrentText(self.options['face_privacy']);fields['face_privacy']=privacy;ff.addRow('Privacy mode',privacy)
        for key,label,values in [('face_resolution','Face input longest side',['320','480','640']),('face_interval','Detect every N frames',['1','2','3','5'])]:
            w=QComboBox();w.addItems(values);w.setCurrentText(self.options[key]);fields[key]=w;ff.addRow(label,w)
        face_conf=QDoubleSpinBox();face_conf.setRange(.30,.95);face_conf.setSingleStep(.05);face_conf.setValue(self.options['face_confidence']);ff.addRow('Face confidence',face_conf)
        strength=QSpinBox();strength.setRange(10,100);strength.setValue(self.options['face_strength']);strength.setSuffix('%');ff.addRow('Mask strength',strength)
        padding=QSpinBox();padding.setRange(0,100);padding.setValue(self.options['face_padding']);padding.setSuffix('%');ff.addRow('Extra coverage per side',padding)
        notice=QLabel('Privacy modes enable detection. Missed faces may remain visible. Review recordings.');notice.setWordWrap(True);ff.addRow(notice)
        face_live=QLabel(self.face_status.text());face_live.setWordWrap(True);ff.addRow(face_live)
        table=QTableWidget(0,3);table.setHorizontalHeaderLabels(['ID','Confidence','Visible span']);table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers);table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch);ff.addRow(table)
        def refresh_faces():
            face_live.setText(self.face_status.text());table.setRowCount(len(self.face_rows))
            for row,(ident,score,duration) in enumerate(self.face_rows):
                for col,value in enumerate((str(ident),f'{score:.0%}',f'{duration:.1f}s')):table.setItem(row,col,QTableWidgetItem(value))
        def focus_face(row,col):
            item=table.item(row,0)
            if item and self.worker:self.worker.config.face_focus=int(item.text())
        table.cellClicked.connect(focus_face)
        clear_focus=QPushButton('Clear face focus');clear_focus.clicked.connect(lambda:setattr(self.worker.config,'face_focus',None) if self.worker else None);ff.addRow(clear_focus)
        face_timer=QTimer(dialog);face_timer.timeout.connect(refresh_faces);face_timer.start(500);refresh_faces()
        preset=QComboBox();preset.addItems(['Lightweight','Balanced','High accuracy']);preset.setCurrentText(self.preset.currentText());forms['Performance'].addRow('Preset',preset)
        live=QLabel(self.status.text());forms['Performance'].addRow(live)
        timer=QTimer(dialog);timer.timeout.connect(lambda:live.setText(self.status.text()));timer.start(500)
        mode=QComboBox();mode.addItems(['Calibration','Detection zone','Crossing line']);forms['Analytics'].addRow('Mode',mode)
        width=QDoubleSpinBox();width.setRange(0.1,1000);width.setValue(4);forms['Analytics'].addRow('Width (metres)',width)
        depth=QDoubleSpinBox();depth.setRange(0.1,1000);depth.setValue(6);forms['Analytics'].addRow('Depth (metres)',depth)
        units=QComboBox();units.addItems(['mph','km/h','m/s']);units.setCurrentText(self.units);forms['Analytics'].addRow('Speed units',units)
        draw=QPushButton('Draw on live feed');forms['Analytics'].addRow(draw)
        clear=QPushButton('Clear geometry');forms['Analytics'].addRow(clear)
        forms['Analytics'].addRow(QLabel('One mode per camera. Save profiles to remember geometry.'))
        action=[]
        draw.clicked.connect(lambda:(action.append('draw'),dialog.accept()))
        clear.clicked.connect(lambda:(action.append('clear'),dialog.accept()))
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);buttons.accepted.connect(dialog.accept);buttons.rejected.connect(dialog.reject);outer.addWidget(buttons)
        if dialog.exec():
            self.options.update({k:w.currentText() for k,w in fields.items()});self.options.update({k:w.isChecked() for k,w in checks.items()});self.options.update(fps=fps.value(),confidence=conf.value(),face_confidence=face_conf.value(),face_strength=strength.value(),face_padding=padding.value());self.preset.setCurrentText(preset.currentText());self.apply_live();self.rescale()
            self.units=units.currentText()
            if self.worker:self.worker.units=self.units
            if action and action[0]=='clear':self.clear_geometry()
            elif action and action[0]=='draw':self.begin_pick(mode.currentText(),width.value(),depth.value())
    def key(self):
        return [self.source.text().strip(),self.options['flip'],self.options['rotation'],self.options['resolution']]
    def clear_geometry(self):
        self.geometry=None;self.geometry_key=None;self.pick_mode=None;self.points=[]
        if self.worker:self.worker.analytics_spec=None
        self.spatial.setText('Spatial analytics off')
    def begin_pick(self,mode,width,depth):
        if not self.worker or not self.worker.isRunning() or self.image is None:
            self.spatial.setText('Start the camera before drawing');return
        self.pick_mode=mode;self.points=[];self.dimensions=(width,depth)
        self.options['zoom']='1x';self.rescale()
        self.spatial.setText('Click two endpoints' if mode=='Crossing line' else 'Click top-left, top-right, bottom-right, bottom-left')
    def pick_point(self,event):
        if not self.pick_mode or not self.worker or not self.worker.isRunning():return
        pix=self.feed.pixmap()
        if pix is None or pix.isNull():return
        x=(event.position().x()-(self.feed.width()-pix.width())/2)/pix.width();y=(event.position().y()-(self.feed.height()-pix.height())/2)/pix.height()
        if not (0<=x<=1 and 0<=y<=1):return
        self.points.append((x,y));needed=2 if self.pick_mode=='Crossing line' else 4
        self.spatial.setText(f'Points: {len(self.points)}/{needed}')
        if len(self.points)==needed:
            pts=np.float32(self.points);valid=np.linalg.norm(pts[1]-pts[0])>0.01 if needed==2 else cv2.isContourConvex(pts) and abs(cv2.contourArea(pts))>0.0001
            if valid:
                self.geometry=[self.pick_mode,[list(p) for p in self.points],*self.dimensions];self.geometry_key=self.key();self.worker.analytics_spec=self.geometry;self.spatial.setText('Spatial analytics active')
            else:self.spatial.setText('Invalid points — draw again')
            self.pick_mode=None;self.points=[]
    def apply_live(self,*args):
        if not self.worker or not self.worker.isRunning():return
        cfg=self.worker.config
        if (cfg.flip,cfg.rotation,cfg.ai_enabled)!=(self.options['flip'],self.options['rotation'],self.options['ai_enabled']):self.clear_geometry()
        for key in ('flip','rotation','confidence','category','palette','trails','labels','ai_enabled','face_enabled','face_confidence','face_landmarks','face_ids','face_trails','face_privacy','face_strength','face_padding','face_quality','face_resolution','face_interval'):setattr(cfg,key,self.options[key])
        cfg.heatmap=self.heat.isChecked()
        cfg.imgsz,cfg.process_every={'Lightweight':(320,3),'Balanced':(416,1),'High accuracy':(640,1)}[self.preset.currentText()]
    def snapshot(self):
        if self.image is None:return
        path,_=QFileDialog.getSaveFileName(self,'Save screenshot','camera.png','PNG (*.png)')
        if path:self.status.setText('Screenshot saved' if self.image.save(path) else 'Screenshot failed')
    def controls(self,active):
        self.go.setEnabled(not active);self.source.setEnabled(not active)
        for w in (self.pause,self.stop,self.record):w.setEnabled(active)
    def start(self):
        if self.worker and self.worker.isRunning():return
        self.timer.stop();self.wanted=True
        cfg=Settings.load();cfg.source=self.source.text().strip();cfg.focus_id=None;cfg.category='All';cfg.heatmap=self.heat.isChecked()
        cfg.width,cfg.height=map(int,self.options['resolution'].split('x'))
        cfg.camera_fps=self.options['fps'];cfg.log_events=False
        for key in ('flip','rotation','confidence','category','palette','trails','labels','ai_enabled','face_enabled','face_confidence','face_landmarks','face_ids','face_trails','face_privacy','face_strength','face_padding','face_quality','face_resolution','face_interval'):setattr(cfg,key,self.options[key])
        cfg.imgsz,cfg.process_every={'Lightweight':(320,3),'Balanced':(416,1),'High accuracy':(640,1)}[self.preset.currentText()]
        self.worker=CameraWorker(cfg)
        self.alert_panel.reset();self.alert_panel.apply(self.worker)
        cfg.face_focus=None
        self.face_count=0;self.face_rows=[];self.image=None;self.feed.clear();self.feed.setText('Starting…')
        self.worker.units=self.units
        if self.geometry and self.geometry_key==self.key():self.worker.analytics_spec=self.geometry
        elif self.geometry:self.clear_geometry()
        self.worker.frame_ready.connect(self.render)
        self.worker.status.connect(self.status.setText)
        self.worker.error.connect(self.status.setText)
        self.worker.finished.connect(self.finished)
        self.controls(True);self.worker.start()
    def render(self,image,counts):
        self.performance.update_counts(counts)
        self.alert_panel.receive(counts.get('alert_events',[]))
        self.image=image;self.count=counts['objects']
        self.face_count=counts.get('faces',0);total,peak,self.face_rows=counts.get('face_stats',(0,0,[]));error=counts.get('face_error','')
        self.face_status.setText('Face error: '+error if error else f"Faces {self.face_count} | Tracks {total} | Peak {peak} | {self.options['face_privacy']}" if self.options['face_enabled'] or self.options['face_privacy']!='Normal' else 'Faces: off')
        if self.worker and not self.worker.recording:self.record.setText('Record')
        self.status.setText(f"Online | {counts['fps']:.1f} FPS | {self.count} objects")
        ms=counts.get('inference_ms');timing=f'{ms:.1f} ms' if ms is not None else 'AI off / waiting'
        self.status.setText(f"Online | {counts['fps']:.1f} FPS | {self.count} visible | {timing}")
        self.stats.setText(f"People {counts['people']} | Vehicles {counts['vehicles']} | Moving {counts['moving']} | Stationary {counts['stationary']} | Peak {counts['peak']} | Unique {counts['unique']}")
        ms=counts.get('face_ms');quality_rows=counts.get('face_quality_rows',[])
        if ms is not None:self.face_status.setText(self.face_status.text()+f' | YuNet {ms:.1f} ms')
        if quality_rows:self.face_status.setText(self.face_status.text()+' | '+', '.join(f'#{row[0]} quality {row[1]}/100' for row in quality_rows))
        if not self.pick_mode and self.geometry:self.spatial.setText(counts.get('analytics_summary',''))
        self.rescale()
    def rescale(self):
        if self.image is not None:
            from PySide6.QtGui import QPixmap
            zoom=float(self.options['zoom'].rstrip('x'));w=self.image.width();h=self.image.height();cw=max(1,int(w/zoom));ch=max(1,int(h/zoom))
            cropped=self.image.copy((w-cw)//2,(h-ch)//2,cw,ch)
            self.feed.setPixmap(QPixmap.fromImage(cropped).scaled(self.feed.size(),Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
    def resizeEvent(self,event):
        super().resizeEvent(event);QTimer.singleShot(0,self.rescale)
    def toggle_pause(self):
        if self.worker:
            self.worker.paused=not self.worker.paused
            self.pause.setText('Resume' if self.worker.paused else 'Pause')
            if self.worker.paused:self.status.setText('Paused');self.stats.setText('Paused');self.count=0;self.face_count=0;self.face_rows=[];self.face_status.setText('Faces: paused')
    def stop_feed(self):
        self.wanted=False;self.timer.stop()
        if self.worker:self.worker.stop()
        self.count=0;self.face_count=0;self.face_rows=[]
    def finished(self):
        self.face_count=0;self.face_rows=[];self.face_status.setText('Faces: offline')
        self.pick_mode=None;self.points=[];self.spatial.setText('Saved geometry' if self.geometry else 'Spatial analytics off');self.stats.setText('No active statistics');self.count=0;self.controls(False);self.pause.setText('Pause');self.record.setText('Record')
        if self.wanted and self.retry.isChecked() and self.source.text().startswith(('rtsp://','http://','https://','rtmp://')):
            self.status.setText('Reconnecting in 5 seconds');self.timer.start(5000);self.stop.setEnabled(True)
        else:self.status.setText('Offline')
    def toggle_record(self):
        w=self.worker
        if not w or not w.isRunning():return
        if w.recording:
            w.recording=False;self.record.setText('Record');return
        path,_=QFileDialog.getSaveFileName(self,'Record camera','camera.mp4','MP4 (*.mp4)')
        if path:w.record_path=path;w.recording=True;self.record.setText('Stop recording')

class MultiWindow(QMainWindow):
    def __init__(self):
        super().__init__();self.setWindowTitle('ARGUS Vision | Multi-camera');self.resize(1300,850);self.setStyleSheet(STYLE)
        try:
            profiles=json.loads(PROFILE.read_text(encoding='utf8'))
            if not isinstance(profiles,list):profiles=[]
        except (OSError,ValueError):profiles=[]
        root=QWidget();self.setCentralWidget(root);layout=QVBoxLayout(root)
        layout.addWidget(SystemMonitor())
        bar=QHBoxLayout();layout.addLayout(bar)
        self.summary=QLabel('Offline');bar.addWidget(self.summary)
        about=QPushButton('About');about.setToolTip('About ARGUS Vision');about.clicked.connect(self.show_about);bar.addWidget(about)
        alerts=QPushButton('All alerts');alerts.clicked.connect(lambda:dashboard(self,self.tiles));bar.addWidget(alerts)
        self.view=QComboBox();self.view.addItems(['Quad','Dual','Camera 1','Camera 2','Camera 3','Camera 4']);bar.addWidget(self.view)
        save=QPushButton('Save profiles');save.clicked.connect(self.save);bar.addWidget(save)
        start=QPushButton('Start visible');start.clicked.connect(self.start_visible);bar.addWidget(start)
        stop=QPushButton('Stop all');stop.clicked.connect(self.stop_all);bar.addWidget(stop)
        full=QPushButton('Fullscreen');full.clicked.connect(lambda:self.showNormal() if self.isFullScreen() else self.showFullScreen());bar.addWidget(full)
        scroll=QScrollArea();scroll.setWidgetResizable(True)
        workspace=QWidget();self.grid=QGridLayout(workspace);scroll.setWidget(workspace);layout.addWidget(scroll,1)
        self.tiles=[Tile(i,profiles[i] if i<len(profiles) and isinstance(profiles[i],dict) else {}) for i in range(4)]
        for tile in self.tiles:tile.enlarge.connect(self.enlarge_tile)
        self.view.currentTextChanged.connect(self.layout_tiles);self.layout_tiles()
        self.clock=QTimer(self);self.clock.timeout.connect(self.refresh);self.clock.start(500)
    def show_about(self):
        from about_dialog import AboutDialog
        AboutDialog(self).exec()

    def layout_tiles(self,*args):
        mode=self.view.currentText()
        indices=list(range(4)) if mode=='Quad' else [0,1] if mode=='Dual' else [int(mode[-1])-1]
        for tile in self.tiles:self.grid.removeWidget(tile);tile.hide()
        for j,i in enumerate(indices):
            self.grid.addWidget(self.tiles[i],j//2,j%2);self.tiles[i].show()
    def enlarge_tile(self,index):
        target=f'Camera {index+1}'
        self.view.setCurrentText('Quad' if self.view.currentText()==target else target)
    def start_visible(self):
        for tile in self.tiles:
            if tile.isVisible() and tile.source.text().strip():tile.start()
    def refresh(self):
        active=sum(bool(t.worker and t.worker.isRunning()) for t in self.tiles)
        self.summary.setText(f'Running workers: {active} | Visible detections: {sum(t.count for t in self.tiles)} | Faces: {sum(t.face_count for t in self.tiles)} (not deduplicated)')
    def save(self):
        try:
            PROFILE.parent.mkdir(parents=True,exist_ok=True)
            PROFILE.write_text(json.dumps([t.profile() for t in self.tiles],indent=2),encoding='utf8')
            self.summary.setText('Profiles saved locally')
        except OSError as e:self.summary.setText(str(e))
    def stop_all(self):
        for t in self.tiles:t.stop_feed()
    def closeEvent(self,event):
        self.stop_all()
        for t in self.tiles:
            if t.worker and not t.worker.wait(1500):event.ignore();return
        event.accept()
