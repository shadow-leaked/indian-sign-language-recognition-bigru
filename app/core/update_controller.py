"""Qt controller for release checks and consented, checksum-verified downloads."""
from pathlib import Path
import threading
from PySide6.QtCore import QObject, Signal, Slot, Property, QSettings, QTimer
from app import config, metadata
from app.core import update_feed as feed

class UpdateController(QObject):
    changed = Signal()
    finished = Signal(object)
    progressed = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._installed = str(metadata.APP_VERSION)
        self._settings=QSettings()
        self._preview=self._settings.value("updates/preview", "alpha" in self._installed, type=bool)
        self._auto=self._settings.value("updates/autoCheck",False,type=bool)
        self._download_auto=self._settings.value("updates/autoDownload",False,type=bool)
        self._status="Not checked yet."
        self._busy=False
        self._release=None
        self._progress=0
        self._saved=""
        self.finished.connect(self._complete)
        self.progressed.connect(self._set_progress)
        if self._auto:
            QTimer.singleShot(2500,self.checkNow)

    @Property(str,constant=True)
    def installedVersion(self): return self._installed
    @Property(str,notify=changed)
    def status(self): return self._status
    @Property(bool,notify=changed)
    def busy(self): return self._busy
    @Property(bool,notify=changed)
    def preview(self): return self._preview
    @Property(bool,notify=changed)
    def autoCheck(self): return self._auto
    @Property(bool,notify=changed)
    def autoDownload(self): return self._download_auto
    @Property(str,notify=changed)
    def latestVersion(self): return self._release["tag"] if self._release else ""
    @Property(str,notify=changed)
    def releaseNotes(self): return self._release["notes"] if self._release else ""
    @Property(str,notify=changed)
    def releaseDate(self): return self._release["published"] if self._release else ""
    @Property(bool,notify=changed)
    def canDownload(self): return bool(self._release and self._release["asset"] and not self._busy and not self._saved)
    @Property(str,notify=changed)
    def assetSize(self):
        asset=self._release["asset"] if self._release else None
        return f'{asset["size"]/1048576:.1f} MiB' if asset else ""
    @Property(int,notify=changed)
    def progress(self): return self._progress
    @Property(str,notify=changed)
    def savedFile(self): return self._saved

    @Slot(bool)
    def setPreview(self,value):
        if self._busy: return
        self._preview=value
        self._settings.setValue("updates/preview",value)
        self._release=None
        self._saved=""
        self._progress=0
        self._status="Channel changed. Check for updates."
        self.changed.emit()

    @Slot(bool)
    def setAutoCheck(self,value):
        self._auto=value
        self._settings.setValue("updates/autoCheck",value)
        self.changed.emit()

    @Slot(bool)
    def setAutoDownload(self,value):
        self._download_auto=value
        self._settings.setValue("updates/autoDownload",value)
        self.changed.emit()

    def _emit(self,value):
        try: self.finished.emit(value)
        except RuntimeError: pass

    @Slot()
    def checkNow(self):
        if self._busy: return
        self._busy=True
        self._release=None
        self._saved=""
        self._progress=0
        self._status="Checking GitHub releases…"
        self.changed.emit()
        installed,preview=self._installed,self._preview
        def worker():
            try: self._emit(("check",feed.check(installed,preview)))
            except Exception as exc: self._emit(("error",feed.error_message(exc)))
        threading.Thread(target=worker,daemon=True).start()

    @Slot()
    def downloadUpdate(self):
        if not self.canDownload: return
        self._busy=True
        self._progress=0
        self._status="Downloading and verifying ZIP…"
        self.changed.emit()
        asset=dict(self._release["asset"])
        # Only the local application cache receives downloaded files.
        directory=Path(config.ROOT)/"app_data"/"cache"/"updates"
        def worker():
            def progress(value):
                try: self.progressed.emit(value)
                except RuntimeError: pass
            try: self._emit(("download",str(feed.download(asset,directory,progress))))
            except Exception as exc: self._emit(("error",feed.error_message(exc)))
        threading.Thread(target=worker,daemon=True).start()

    @Slot(int)
    def _set_progress(self,value):
        self._progress=value
        self.changed.emit()

    @Slot(object)
    def _complete(self,data):
        kind,value=data
        self._busy=False
        if kind=="check":
            self._release=value
            if value is None:
                self._status="No newer release on this channel."
            elif value["asset"] is None:
                self._status="New release found. No compatible checksum-verified update asset."
            else:
                self._status="New update package available."
        elif kind=="download":
            self._saved=value
            self._status="Download verified. Installation is not enabled in this release."
        else:
            self._status=value
        self.changed.emit()
        if kind=="check" and self._download_auto and self.canDownload:
            self.downloadUpdate()
