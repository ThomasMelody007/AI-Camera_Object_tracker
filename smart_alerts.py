"""Session-local smart alerts."""
from collections import deque
import csv
from pathlib import Path
from uuid import uuid4
import cv2
from PySide6.QtWidgets import QApplication,QListWidget,QCheckBox,QLineEdit
from PySide6.QtWidgets import QDialog,QVBoxLayout,QFormLayout,QComboBox,QSpinBox,QPushButton,QLabel,QPlainTextEdit,QDialogButtonBox,QFileDialog
from PySide6.QtCore import QTimer
DEFAULT=('Off','All',3,10,5)
class AlertEngine:
    def __init__(self):
        self.rule=None;self.seen=set();self.still={};self.fired=set();self.last=None;self.above=False
    def update(self,objects,events,now,rule):
        if rule!=self.rule:self.__init__();self.rule=rule
        mode,category,count,seconds,cooldown=rule
        if mode=='Off':return []
        def match(o):
            c=o['class']
            return category=='All' or category=='People' and c=='person' or category=='Vehicles' and c in {'car','truck','bus','motorcycle','bicycle','train','boat','airplane'} or category=='Animals' and c in {'bird','cat','dog','horse','sheep','cow','elephant','bear','zebra','giraffe'}
        selected=[o for o in objects if match(o)]
        ids={o['id'] for o in selected};messages=[]
        if mode=='Object detected':
            messages=[f"{o['class']} #{o['id']} detected" for o in selected if o['id'] not in self.seen]
        elif mode=='Object count':
            above=len(selected)>=count
            if above and not self.above:messages=[f'Object count reached {len(selected)}']
            self.above=above
        elif mode=='Stationary object':
            still={o['id'] for o in selected if o.get('direction')=='Stationary'}
            self.still={k:v for k,v in self.still.items() if k in still};self.fired.intersection_update(still)
            for k in still:
                self.still.setdefault(k,now)
                if now-self.still[k]>=seconds and k not in self.fired:
                    messages.append(f'Object #{k} stationary for {seconds}s');self.fired.add(k)
        else:messages=[f"{kind}: {o['class']} #{o['id']}" for kind,o in events if kind==mode and match(o)]
        self.seen=ids
        if messages and (self.last is None or now-self.last>=cooldown):
            self.last=now;return [(now,msg) for msg in messages[:20]]
        return []
class MultiAlerts:
    def __init__(self):self.engines={}
    def update(self,objects,events,now,rules):
        self.engines={i:self.engines.get(i,AlertEngine()) for i in range(len(rules))}
        result=[]
        for i,rule in enumerate(rules):
            for t,msg in self.engines[i].update(objects,events,now,tuple(rule[:5])):
                result.append((t,f'[{rule[5]}] {msg}'))
        return result

class AlertPanel(QPushButton):
    def __init__(self,worker,profile=None):
        super().__init__('Smart alerts: off');self.worker=worker;self.history=deque(maxlen=500)
        self.rules=[];self.sound=False;self.folder='';self.snapshot=False;self.clip=0
        if isinstance(profile,dict):
            self.rules=[tuple(r) for r in profile.get('rules',[]) if isinstance(r,(list,tuple)) and len(r)==6][:8]
            self.sound=bool(profile.get('sound',False))
            # Media capture always requires explicit re-enabling.
        self.clicked.connect(self.open);self.update_label()
    def profile(self):return dict(rules=self.rules,sound=self.sound)
    def update_label(self):self.setText(f'Smart alerts: {len(self.rules)} rules')
    def reset(self):self.history.clear();self.update_label()
    def apply(self,w):
        w.alert_rules=tuple(self.rules);w.alert_media=(self.folder,self.snapshot,self.clip)
    def receive(self,events):
        if events:
            self.history.extend(events);self.setText(f'Alerts ({len(self.history)}): {events[-1][1]}')
            if self.sound:QApplication.beep()
    def open(self):
        d=QDialog(self);d.setWindowTitle('Advanced smart alerts');layout=QVBoxLayout(d)
        rules=list(self.rules);listing=QListWidget();layout.addWidget(listing)
        def redraw():
            listing.clear()
            for rule in rules:listing.addItem(f'{rule[5]} | {rule[0]} | {rule[1]} | cooldown {rule[4]}s')
        redraw()
        form=QFormLayout();layout.addLayout(form)
        mode=QComboBox();mode.addItems(['Object detected','Zone entry','Zone exit','Line crossing','Stationary object','Object count']);form.addRow('Rule',mode)
        cat=QComboBox();cat.addItems(['All','People','Vehicles','Animals']);form.addRow('Category',cat)
        severity=QComboBox();severity.addItems(['Low','Medium','High']);form.addRow('Severity',severity)
        spins=[]
        for label,value in zip(['Count threshold','Stationary seconds','Cooldown seconds'],DEFAULT[2:]):
            w=QSpinBox();w.setRange(1,3600);w.setValue(value);form.addRow(label,w);spins.append(w)
        add=QPushButton('Add rule (max 8)');remove=QPushButton('Remove selected rule');layout.addWidget(add);layout.addWidget(remove)
        def add_rule():
            if len(rules)<8:rules.append((mode.currentText(),cat.currentText(),*(w.value() for w in spins),severity.currentText()));redraw()
        def remove_rule():
            i=listing.currentRow()
            if i>=0:rules.pop(i);redraw()
        add.clicked.connect(add_rule);remove.clicked.connect(remove_rule)
        sound=QCheckBox('Sound notification');sound.setChecked(self.sound);layout.addWidget(sound)
        snap=QCheckBox('Save annotated screenshot');snap.setChecked(self.snapshot);layout.addWidget(snap)
        clip=QSpinBox();clip.setRange(0,120);clip.setValue(self.clip);clip.setSuffix(' s');form.addRow('Post-event clip (0 = off)',clip)
        folder=QLineEdit(self.folder);form.addRow('Media folder',folder)
        browse=QPushButton('Choose media folder');browse.clicked.connect(lambda:folder.setText(QFileDialog.getExistingDirectory(d,'Media folder') or folder.text()));layout.addWidget(browse)
        note=QLabel('Media is opt-in; detected faces are masked only when privacy mode is active. Review saved media. Spatial rules require matching geometry.');note.setWordWrap(True);layout.addWidget(note)
        history=QPlainTextEdit();history.setReadOnly(True);layout.addWidget(history)
        def refresh():
            value='\n'.join(f'{t:.1f}s | {msg}' for t,msg in self.history)
            if history.toPlainText()!=value:history.setPlainText(value)
        timer=QTimer(d);timer.timeout.connect(refresh);timer.start(500);refresh()
        export=QPushButton('Export alert history CSV');layout.addWidget(export)
        def save():
            path,_=QFileDialog.getSaveFileName(d,'Export alerts','alerts.csv','CSV (*.csv)')
            if path:
                try:
                    with open(path,'w',newline='',encoding='utf8') as f:
                        writer=csv.writer(f);writer.writerow(['session_seconds','event']);writer.writerows(self.history)
                except OSError as e:note.setText(str(e))
        export.clicked.connect(save)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);buttons.rejected.connect(d.reject);layout.addWidget(buttons)
        def accept():
            if (snap.isChecked() or clip.value()) and not Path(folder.text()).is_dir():note.setText('Choose an existing media folder first.');return
            d.accept()
        buttons.accepted.connect(accept)
        if d.exec():
            self.rules=rules;self.sound=sound.isChecked();self.snapshot=snap.isChecked();self.clip=clip.value();self.folder=folder.text()
            w=self.worker()
            if w:self.apply(w)
            self.update_label()

class AlertMedia:
    def __init__(self):self.writer=None;self.remaining=0;self.size=None
    def close(self):
        if self.writer is not None:self.writer.release()
        self.writer=None;self.remaining=0
    def update(self,frame,events,options,fps):
        folder,snapshot,clip=options
        h,w=frame.shape[:2]
        if self.writer is not None and (not clip or self.size!=(w,h)):self.close()
        if events and folder:
            base=Path(folder)/('alert_'+uuid4().hex)
            if snapshot and not cv2.imwrite(str(base)+'.jpg',frame):raise OSError('Alert screenshot failed')
            if clip and self.writer is None:
                self.writer=cv2.VideoWriter(str(base)+'.mp4',cv2.VideoWriter_fourcc(*'mp4v'),float(fps),(w,h))
                if not self.writer.isOpened():self.close();raise OSError('Alert clip failed')
                self.size=(w,h);self.remaining=max(1,round(clip*fps))
        if self.writer is not None:
            self.writer.write(frame);self.remaining-=1
            if self.remaining<=0:self.close()

def dashboard(parent,tiles):
    d=QDialog(parent);d.setWindowTitle('All camera alerts');layout=QVBoxLayout(d);history=QPlainTextEdit();history.setReadOnly(True);layout.addWidget(history)
    def refresh():
        value='\n'.join(f'{tile.name.text()} | {t:.1f}s | {msg}' for tile in tiles for t,msg in tile.alert_panel.history)
        if history.toPlainText()!=value:history.setPlainText(value)
    timer=QTimer(d);timer.timeout.connect(refresh);timer.start(500);refresh();d.resize(720,450);d.exec()
