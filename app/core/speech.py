"""Session-local voice output, using asynchronous Windows SAPI via Qt."""
import re
import math
from PySide6.QtCore import QObject, Signal, Slot, Property


class Speech(QObject):
    changed = Signal()

    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.engine = None
        self._voices = []
        self._index = -1
        self._automatic = False  # Explicit opt-in every session.
        self._last = None
        self._rate = 0.0
        self._volume = 1.0
        self._status = "Offline speech unavailable"
        try:
            from PySide6.QtTextToSpeech import QTextToSpeech
            self.State = QTextToSpeech.State
            if "sapi" not in QTextToSpeech.availableEngines():
                return
            self.engine = QTextToSpeech("sapi", parent=self)
            self._voices = self.engine.availableVoices()
            self._rate = self._bounded(settings.value("speech/rate", 0., type=float), -1., 1., 0.)
            self._volume = self._bounded(settings.value("speech/volume", 1., type=float), 0., 1., 1.)
            self.engine.setRate(self._rate)
            self.engine.setVolume(self._volume)
            name = settings.value("speech/voice", self.engine.voice().name(), type=str)
            self._index = next((i for i, v in enumerate(self._voices) if v.name() == name), -1)
            if self._index >= 0:
                self.engine.setVoice(self._voices[self._index])
            self.engine.stateChanged.connect(self._state)
            self._state(self.engine.state())
        except Exception:
            self.engine = None
            self._status = "Offline speech unavailable"

    @staticmethod
    def _bounded(value, low, high, default):
        try:
            value = float(value)
            return max(low, min(high, value)) if math.isfinite(value) else default
        except (TypeError, ValueError):
            return default

    def _state(self, state):
        if state == self.State.Error:
            self._automatic = False
            self._last = None
        self._status = {
            self.State.Ready: "Offline speech ready",
            self.State.Speaking: "Speaking",
            self.State.Error: "Speech engine error",
        }.get(state, "Speech engine busy")
        self.changed.emit()

    @Property(bool, notify=changed)
    def available(self):
        return self.engine is not None and self.engine.state() != self.State.Error

    @Property(bool, notify=changed)
    def speaking(self):
        return self.engine is not None and self.engine.state() == self.State.Speaking

    @Property(str, notify=changed)
    def status(self):
        return self._status

    @Property(bool, notify=changed)
    def automatic(self):
        return self._automatic

    @Property('QStringList', notify=changed)
    def voices(self):
        return [v.name() for v in self._voices]

    @Property(int, notify=changed)
    def voiceIndex(self):
        return self._index

    @Property(float, notify=changed)
    def rate(self):
        return self._rate

    @Property(float, notify=changed)
    def volume(self):
        return self._volume

    @Slot(bool)
    def setAutomatic(self, value):
        enabled = bool(value) and self.available
        if enabled == self._automatic:
            return
        self._automatic = enabled
        self._last = None
        if not enabled:
            self.stop()
        self.changed.emit()

    @Slot(int)
    def setVoice(self, index):
        if self.available and 0 <= index < len(self._voices):
            self.stop()
            self.engine.setVoice(self._voices[index])
            self._index = index
            self.settings.setValue("speech/voice", self._voices[index].name())
            self.changed.emit()

    @Slot(float)
    def setRate(self, value):
        if self.available:
            self._rate = self._bounded(value, -1., 1., self._rate)
            self.engine.setRate(self._rate)
            self.settings.setValue("speech/rate", self._rate)
            self.changed.emit()

    @Slot(float)
    def setVolume(self, value):
        if self.available:
            self._volume = self._bounded(value, 0., 1., self._volume)
            self.engine.setVolume(self._volume)
            self.settings.setValue("speech/volume", self._volume)
            self.changed.emit()

    def say(self, label):
        if not self._automatic or not self.available or not isinstance(label, str):
            return False
        text = re.sub(r"^\d+\.\s*", "", label).strip()
        if not text:
            return False
        try:
            self.engine.stop()
            self.engine.say(text)
            return self.available
        except Exception:
            self._automatic = False
            self._last = None
            self._status = "Speech playback failed"
            self.changed.emit()
            return False

    def recognized(self, label, continuous):
        if label is None:
            self._last = None
            return
        if self._automatic and (not continuous or label != self._last):
            if self.say(label):
                self._last = label

    @Slot()
    def stop(self):
        self._last = None
        if self.engine is not None:
            try:
                self.engine.stop()
            except Exception:
                self._automatic = False
                self._status = "Speech stop failed"
        self.changed.emit()
