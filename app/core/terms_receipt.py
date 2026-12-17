import hashlib
import json
import os
import uuid
from pathlib import Path
from datetime import datetime, timezone
from PySide6.QtCore import QObject, Slot
from PySide6.QtWidgets import QMessageBox, QFileDialog, QCheckBox
from app.metadata import APP_VERSION

REV = "1.0"
TEXT = """ISL Recognition • Private research test • Terms 1.0
Aribam Aditya Sharma

Use the test build and checkpoint only with permission. Do not redistribute restricted weights, datasets or other people's feedback. The original source licence and third-party licences remain unchanged.

Predictions can be wrong. Confirm important messages with the signer. This prototype cannot replace an interpreter for critical decisions.

Use the camera only with permission from everyone in view. Processing is local. Feedback saves landmarks and labels only after separate consent. Administrators can review approved samples for local training. Agreement here does not grant training permission.

Update checks and downloads contact GitHub, which receives normal network information including your IP address.

Accepting stores a random receipt ID, UTC time, app version, terms revision and text fingerprint locally in your user profile. The record stays until you delete it. Exporting makes a copy you can share privately with the developer. No automatic submission. Decline to exit."""
DIGEST = hashlib.sha256(TEXT.encode()).hexdigest()
PATH = Path(os.environ.get("LOCALAPPDATA", Path.home()))/"ISL Recognition"/"agreements"/(DIGEST+".json")

def current():
    try:
        d=json.loads(PATH.read_text(encoding="utf8"))
        if d["sha256"]==DIGEST and d["terms"]==REV and d["accepted"] is True:
            uuid.UUID(d["id"])
            datetime.fromisoformat(d["utc"])
            return {k:d[k] for k in ("accepted","terms","sha256","version","id","utc")}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass

class Agreement(QObject):
    def require(self):
        if current():
            return True
        box=QMessageBox()
        box.setWindowTitle("ISL Recognition | Private test")
        box.setText(TEXT)
        check=QCheckBox("I have read and agree to these terms")
        box.setCheckBox(check)
        accept=box.addButton("Accept and continue", QMessageBox.ButtonRole.AcceptRole)
        decline=box.addButton("Decline and exit", QMessageBox.ButtonRole.RejectRole)
        box.setEscapeButton(decline)
        box.setDefaultButton(decline)
        accept.setEnabled(False)
        check.toggled.connect(accept.setEnabled)
        box.exec()
        if box.clickedButton()!=accept or not check.isChecked():
            return False
        d=dict(accepted=True,terms=REV,sha256=DIGEST,version=str(APP_VERSION),
               id=str(uuid.uuid4()),utc=datetime.now(timezone.utc).isoformat())
        try:
            PATH.parent.mkdir(parents=True,exist_ok=True)
            temp=PATH.with_suffix("."+d["id"]+".tmp")
            temp.write_text(json.dumps(d,indent=2),encoding="utf8")
            temp.replace(PATH)
            return bool(current())
        except OSError:
            QMessageBox.warning(None,"Agreement","Could not save the local receipt. Check folder permissions.")
            return False

    @Slot()
    def reviewTerms(self):
        QMessageBox.information(None,"Private test terms",TEXT)

    @Slot()
    def exportReceipt(self):
        d=current()
        if not d:
            QMessageBox.warning(None,"Receipt unavailable","Restart to review the agreement.")
            return
        name,_=QFileDialog.getSaveFileName(None,"Save a private copy",str(Path.home()/("ISL-receipt-"+d["id"]+".json")),"JSON (*.json)")
        if name:
            try:
                with open(name,"x",encoding="utf8") as out:
                    json.dump(d,out,indent=2)
            except OSError:
                QMessageBox.warning(None,"Export failed","Select a new filename in a writable folder.")
