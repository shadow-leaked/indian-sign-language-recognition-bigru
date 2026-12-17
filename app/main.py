import subprocess, json
import sys, time, sqlite3, hashlib, uuid, threading, logging
from collections import deque
from pathlib import Path
import numpy as np
import cv2, torch, mediapipe as mp
from PySide6.QtCore import QObject, Signal, Slot, Property, QTimer, QUrl, QSettings
from PySide6.QtGui import QGuiApplication, QImage
from PySide6.QtQuick import QQuickImageProvider
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
from app import config, metadata
from app.core.recognition import GRUClassifier, feature_sequence

from app.core.review import Review
from app.core import reporting
from app.core.speech import Speech
import psutil, re

class Preview(QQuickImageProvider):
    def __init__(self):
        super().__init__(QQuickImageProvider.Image)
        self.image = QImage(640,480,QImage.Format_RGB888); self.image.fill(0)
        self.lock = threading.Lock()
    def requestImage(self, id, size, requestedSize):
        with self.lock: im = self.image.copy()
        size.setWidth(im.width()); size.setHeight(im.height())
        return im

class Backend(QObject):
    changed = Signal()
    reviewChanged = Signal()
    frame = Signal()
    result = Signal(object)
    statusSignal = Signal(str)
    def __init__(self, preview):
        super().__init__(); self.preview=preview; self.stop=threading.Event(); self.lock=threading.Lock()
        self.thread=None; self.command=None; self.mode=False; self.recording=False; self.snapshot=None
        self._status='Camera inactive'; self._prediction='No prediction'; self._confidence=0.; self._fps=0.; self._latency=0.; self._revision=0; self._history=[]
        self.settings=QSettings(); self.speech=Speech(self.settings,self); self.speech.changed.connect(self.changed.emit); self._speech_label=None; self._dark=self.settings.value('dark',True,type=bool)
        config.initialize_directories(); self.db=sqlite3.connect(config.DATABASE_PATH)
        self.db.execute('CREATE TABLE IF NOT EXISTS captures (id TEXT PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP, label TEXT, score REAL, feedback TEXT, corrected TEXT, landmarks BLOB)'); self.db.commit()
        self.result.connect(self.on_result); self.statusSignal.connect(self.on_status)
        p=config.BASE_MODEL_PATH
        if hashlib.sha256(p.read_bytes()).hexdigest().upper()!=metadata.MODEL_SHA256: raise RuntimeError('Checkpoint hash mismatch')
        state=torch.load(p,map_location='cpu',weights_only=True); self.labels=list(state['labels']); self.mean=float(state['mean']); self.std=float(state['std'])
        if len(set(self.labels))!=40 or not np.isfinite([self.mean,self.std]).all() or self.std<=0: raise ValueError('Invalid checkpoint metadata')
        self.model=GRUClassifier(40); self.model.load_state_dict(state['model'],strict=True); self.model.eval(); torch.set_num_threads(4)
        self.training_process=None; self.training_log=None; self._training_message="No training running"
        self.review=Review(self.db); self._review_message=""
        self.refresh_history()
        self._report_message=""; self._runtime=""; self._progress=""; self._log_path=None; self._process=psutil.Process(); self._process.cpu_percent(None)
    @Property(str, constant=True)
    def appVersion(self): return metadata.APP_VERSION
    @Property(str, constant=True)
    def releaseName(self): return metadata.APP_RELEASE_NAME
    @Property(QObject, constant=True)
    def speechController(self): return self.speech
    @Property(bool, notify=changed)
    def canSpeak(self): return self._speech_label is not None and self.speech.available and self.speech.automatic
    @Slot()
    def speakPrediction(self):
        if self.canSpeak: self.speech.say(self._speech_label)
    @Slot()
    def updateMetrics(self):
        self._runtime=f"Process CPU: {self._process.cpu_percent(None):.1f}% (100% = one core) | RAM: {self._process.memory_info().rss/1048576:.1f} MiB"
        if self._log_path and self.training:
            try:
                with self._log_path.open("rb") as f:
                    f.seek(max(0,self._log_path.stat().st_size-8192)); tail=f.read().decode("utf-8",errors="replace")
                lines=re.findall(r"Epoch \d+/15 \| validation F1 [0-9.]+",tail)
                if lines: self._progress=lines[-1]
            except OSError: pass
        self.changed.emit()
    @Property(str,notify=changed)
    def runtimeMetrics(self): return self._runtime
    @Property(str,notify=changed)
    def epochProgress(self): return self._progress
    @Property(str,notify=changed)
    def reportMessage(self): return self._report_message
    @Slot()
    def exportResearch(self):
        if not self.review.active() or self.training: return
        try:
            if self.db.execute("PRAGMA quick_check").fetchone()[0]!="ok": raise RuntimeError("Database integrity check failed")
            out=reporting.export(config.REPORTS_DIR,reporting.summary(self.db),reporting.candidates(config.MODEL_REGISTRY_DIR,metadata.MODEL_SHA256))
            self._report_message="Reports saved: "+str(out)
        except Exception as exc: self._report_message="Export failed: "+str(exc)
        self.changed.emit()
    @Property(int,notify=changed)
    def approvedCount(self):
        return self.db.execute("SELECT COUNT(*) FROM captures c JOIN reviews r ON c.id=r.capture_id WHERE r.state='approved'").fetchone()[0] if self.review.active() else 0
    @Property(bool,notify=changed)
    def training(self): return self.training_process is not None and self.training_process.poll() is None
    @Property(str,notify=changed)
    def trainingMessage(self):
        if self.training_process is not None and self.training_process.poll() is not None:
            code=self.training_process.returncode; self.training_process=None
            if self.training_log: self.training_log.close(); self.training_log=None
            self._training_message='Candidate saved. Deployment disabled.' if code==0 else 'Training stopped or failed. See project logs.'
        return self._training_message
    @Property('QStringList',notify=changed)
    def candidates(self):
        if not self.review.active(): return []
        result=[]
        for p in sorted(config.MODEL_REGISTRY_DIR.glob('candidate_*/manifest.json'),reverse=True):
            try:
                m=json.loads(p.read_text(encoding='utf-8')); result.append(f"{p.parent.name} | validation accuracy {m['candidate']['accuracy']:.2%} | F1 {m['candidate']['macro_f1']:.2%} | experimental")
            except (OSError,ValueError,KeyError): continue
        return result
    @Slot()
    def startTraining(self):
        if not self.review.active() or self.training or (self.thread and self.thread.is_alive()): return
        if self.approvedCount<100: self._training_message='Need at least 100 approved samples.'; self.changed.emit(); return
        ident=uuid.uuid4().hex; out=config.MODEL_REGISTRY_DIR/('candidate_'+ident)
        try:
            logdir=config.ROOT/'logs'; logdir.mkdir(exist_ok=True)
            self._log_path=logdir/('FINETUNE_'+ident+'.txt'); self._progress=''
            self.training_log=open(self._log_path,'w',encoding='utf-8')
            self.training_process=subprocess.Popen([sys.executable,'-u','-m','app.core.finetune',str(out)],cwd=config.ROOT,stdout=self.training_log,stderr=subprocess.STDOUT)
            self._training_message='Training in progress. Camera and review changes disabled.'
        except OSError as exc:
            if self.training_log: self.training_log.close(); self.training_log=None
            self._training_message=str(exc)
        self.changed.emit()
    @Slot()
    def cancelTraining(self):
        if self.review.active() and self.training: self.training_process.terminate()
    @Property(bool,notify=changed)
    def adminConfigured(self): return self.review.configured()
    @Property(bool,notify=changed)
    def adminActive(self): return self.review.active()
    @Property(str,notify=changed)
    def reviewMessage(self): return self._review_message
    @Property('QVariantList',notify=reviewChanged)
    def reviewRows(self): return self.review.rows()
    @Slot(str)
    def unlock(self,pin):
        self._review_message=self.review.login(pin); self.changed.emit(); self.reviewChanged.emit()
    @Slot()
    def lockAdmin(self):
        self.review.until=0; self.changed.emit(); self.reviewChanged.emit()
    @Slot(str,str)
    def decide(self,ident,state):
        if self.training: return
        self._review_message=self.review.decide(ident,state,self.labels); self.refresh_history(); self.reviewChanged.emit()
    @Property(str,notify=changed)
    def status(self): return self._status
    @Property(str,notify=changed)
    def prediction(self): return self._prediction
    @Property(float,notify=changed)
    def confidence(self): return self._confidence
    @Property(float,notify=changed)
    def fps(self): return self._fps
    @Property(float,notify=changed)
    def latency(self): return self._latency
    @Property(bool,notify=changed)
    def dark(self): return self._dark
    @Property(bool,notify=changed)
    def running(self): return self.thread is not None and self.thread.is_alive() and not self.stop.is_set()
    @Property(bool,notify=changed)
    def canFeedback(self): return self.snapshot is not None
    @Property('QStringList',constant=True)
    def signLabels(self): return self.labels
    @Property('QStringList',notify=changed)
    def history(self): return self._history
    @Property(int,notify=frame)
    def revision(self): return self._revision
    @Slot()
    def toggleTheme(self): self._dark=not self._dark; self.settings.setValue('dark',self._dark); self.changed.emit()
    @Slot(str)
    def on_status(self,s): self._status=s; self.changed.emit()
    @Slot()
    def toggleCamera(self):
        if self.training: return
        if self.thread and self.thread.is_alive(): self.speech.stop(); self._speech_label=None; self.stop.set(); self.on_status('Stopping camera'); return
        self.speech.stop(); self._speech_label=None; self.stop.clear(); self.snapshot=None; self.command=None; self.thread=threading.Thread(target=self.worker,daemon=True); self.thread.start(); self.changed.emit()
    @Slot()
    def capture(self):
        if self.running:
            with self.lock: self.command='capture'
    @Slot(bool)
    def continuous(self,value):
        with self.lock: self.mode=value; self.command='reset'
    @Slot()
    def clear(self):
        self.speech.stop(); self._speech_label=None; self.snapshot=None; self._prediction='No prediction'; self._confidence=0.; self.changed.emit()
        with self.lock: self.command='reset'
    def worker(self):
        cap=None
        try:
            cap=cv2.VideoCapture(config.CAMERA_INDEX,cv2.CAP_DSHOW)
            if not cap.isOpened(): raise RuntimeError('Camera unavailable')
            cap.set(cv2.CAP_PROP_FRAME_WIDTH,640); cap.set(cv2.CAP_PROP_FRAME_HEIGHT,480)
            self.statusSignal.emit('Camera ready'); frames=deque(maxlen=240); rolling=deque(maxlen=32); recording=False; started=0.; last=0.; previous=''; last_preview=0.
            with mp.solutions.holistic.Holistic(static_image_mode=False,model_complexity=1,smooth_landmarks=True,min_detection_confidence=.5,min_tracking_confidence=.5) as holistic:
                while not self.stop.is_set():
                    ok,im=cap.read(); now=time.monotonic()
                    if not ok: raise RuntimeError('Camera read failed')
                    with self.lock: cmd=self.command; self.command=None; live=self.mode
                    if cmd=='reset': frames.clear(); rolling.clear(); recording=False; previous=''
                    clip=None
                    if cmd=='capture' and not live:
                        if recording: clip=list(frames); recording=False; frames.clear()
                        else: recording=True; frames.clear(); started=now; self.statusSignal.emit('Recording sign')
                    if recording:
                        frames.append(im.copy())
                        if now-started>=8: clip=list(frames); recording=False; frames.clear()
                    if live:
                        rolling.append(im.copy())
                        if len(rolling)==32 and now-last>=1: clip=list(rolling); last=now
                    if now-last_preview>=.05:
                        rgb=cv2.cvtColor(im,cv2.COLOR_BGR2RGB); h,w=rgb.shape[:2]
                        with self.preview.lock: self.preview.image=QImage(rgb.data,w,h,rgb.strides[0],QImage.Format_RGB888).copy()
                        self._fps=1/max(now-last_preview,.001) if last_preview else 0.; last_preview=now; self._revision+=1
                    if clip is not None:
                        self.statusSignal.emit('Processing sign'); start=time.perf_counter()
                        if len(clip)<8: self.result.emit((None,0.,None,0.,'Recording too short')); continue
                        holistic.reset(); x=feature_sequence([clip[i] for i in np.linspace(0,len(clip)-1,32).astype(int)],holistic)
                        if np.maximum(x[:,138],x[:,139]).mean()<.25 or not np.isfinite(x).all(): self.result.emit((None,0.,None,0.,'Insufficient landmarks')); previous=''; continue
                        z=x.copy(); a=z[:,:138]; mask=a!=0; a[mask]=(a[mask]-self.mean)/self.std; z=np.clip(z,-10,10)
                        with torch.inference_mode(): scores=torch.softmax(self.model(torch.from_numpy(z[None])),1)[0]; score,index=scores.max(0)
                        label=self.labels[int(index)]; confidence=float(score); elapsed=(time.perf_counter()-start)*1000
                        if not live or label!=previous or confidence<config.CONFIDENCE_THRESHOLD: self.result.emit((label,confidence,x,elapsed,'Camera ready'))
                        previous=label if confidence>=config.CONFIDENCE_THRESHOLD else ''
                        self.statusSignal.emit('Camera ready')
        except Exception as exc: logging.exception('Camera worker'); self.statusSignal.emit(str(exc))
        finally:
            if cap is not None: cap.release()
            self.stop.set(); self.statusSignal.emit('Camera stopped')
    @Slot(object)
    def on_result(self,data):
        label,score,x,elapsed,status=data; self._status=status; self._confidence=score; self._latency=elapsed
        self._prediction=(label if score>=config.CONFIDENCE_THRESHOLD else 'Uncertain: '+label) if label else status
        self.snapshot=(uuid.uuid4().hex,label,score,x) if label else None
        self._speech_label=label if label in self.labels and np.isfinite(score) and score>=config.CONFIDENCE_THRESHOLD else None
        if not self.stop.is_set():
            self.speech.recognized(self._speech_label, self.mode)
        else:
            self._speech_label=None
        self.changed.emit()
    @Slot(str,str,bool)
    def feedback(self,kind,corrected,consent):
        if not self.snapshot or not consent or kind not in ('correct','incorrect'): return
        ident,label,score,x=self.snapshot
        if kind=='correct': corrected=label
        if corrected not in self.labels: return
        self.db.execute('INSERT INTO captures(id,label,score,feedback,corrected,landmarks) VALUES(?,?,?,?,?,?)',(ident,label,score,kind,corrected,x.astype('<f4').tobytes())); self.db.commit(); self.snapshot=None; self.refresh_history(); self.reviewChanged.emit(); self.on_status('Feedback saved for future review')
    def refresh_history(self):
        self._history=[f'{t} | {l} | {s:.1%} | {f}: {c}' for t,l,s,f,c in self.db.execute('SELECT created,label,score,feedback,corrected FROM captures ORDER BY created DESC LIMIT 200')]; self.changed.emit()
    def close(self):
        self.speech.stop()
        if self.training:
            self.training_process.terminate(); self.training_process.wait(timeout=10)
        if self.training_log: self.training_log.close()
        self.stop.set()
        if self.thread: self.thread.join(timeout=10)
        self.db.close()

def main():
    QQuickStyle.setStyle("Basic")
    from PySide6.QtWidgets import QApplication
    app=QApplication(sys.argv); app.setApplicationName(metadata.APP_NAME); app.setOrganizationName(metadata.DEVELOPER); app.setApplicationVersion(metadata.APP_VERSION)
    # ISL monogram branding
    from PySide6.QtGui import QIcon
    app.setWindowIcon(QIcon(str(Path(__file__).resolve().parent / "assets" / "branding" / "isl.ico")))
    from app.core.terms_receipt import Agreement
    agreement = Agreement()
    if not agreement.require(): return 0
    preview=Preview(); backend=Backend(preview); engine=QQmlApplicationEngine(); engine.addImageProvider('camera',preview); engine.rootContext().setContextProperty('backend',backend)
    from app.core.update_controller import UpdateController
    engine.rootContext().setContextProperty("agreement", agreement)
    updates = UpdateController()
    engine.rootContext().setContextProperty("updates", updates)
    timer=QTimer(); timer.timeout.connect(backend.frame.emit); timer.timeout.connect(backend.changed.emit); timer.start(100)
    metrics_timer=QTimer(); metrics_timer.timeout.connect(backend.updateMetrics); metrics_timer.start(1000)
    engine.load(QUrl.fromLocalFile(str(config.QML_DIR/'Main.qml')))
    if not engine.rootObjects(): backend.close(); return 1
    app.aboutToQuit.connect(timer.stop)
    app.aboutToQuit.connect(metrics_timer.stop)
    if '--smoke-test' in sys.argv: QTimer.singleShot(2000,app.quit)
    code = app.exec()
    timer.stop()
    for window in engine.rootObjects():
        window.deleteLater()
    from PySide6.QtCore import QCoreApplication, QEvent
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    backend.close()
    return code
if __name__=='__main__': sys.exit(main())
