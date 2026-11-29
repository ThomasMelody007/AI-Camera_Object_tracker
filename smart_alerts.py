"""Session-local smart alerts."""
from collections import deque
import csv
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
class AlertPanel(QPushButton):
    def __init__(self,worker):
        super().__init__('Smart alerts: off');self.worker=worker;self.rule=DEFAULT;self.history=deque(maxlen=500);self.clicked.connect(self.open)
    def reset(self):
        self.history.clear();self.setText('Smart alerts: '+self.rule[0])
    def receive(self,events):
        if events:
            self.history.extend(events);self.setText(f'Alerts ({len(self.history)}): {events[-1][1]}')
    def open(self):
        d=QDialog(self);d.setWindowTitle('Smart alerts');layout=QVBoxLayout(d);form=QFormLayout();layout.addLayout(form)
        mode=QComboBox();mode.addItems(['Off','Object detected','Zone entry','Zone exit','Line crossing','Stationary object','Object count']);mode.setCurrentText(self.rule[0]);form.addRow('Rule',mode)
        cat=QComboBox();cat.addItems(['All','People','Vehicles','Animals']);cat.setCurrentText(self.rule[1]);form.addRow('Category',cat)
        spins=[]
        for label,value in zip(['Count threshold','Stationary seconds','Cooldown seconds'],self.rule[2:]):
            w=QSpinBox();w.setRange(1,3600);w.setValue(value);form.addRow(label,w);spins.append(w)
        note=QLabel('One rule per feed. Spatial alerts require matching geometry. Cooldown suppresses repeated events.');note.setWordWrap(True);layout.addWidget(note)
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
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);buttons.accepted.connect(d.accept);buttons.rejected.connect(d.reject);layout.addWidget(buttons)
        if d.exec():
            self.rule=(mode.currentText(),cat.currentText(),*(w.value() for w in spins));w=self.worker()
            if w:w.alert_rule=self.rule
            self.setText('Smart alerts: '+self.rule[0])
