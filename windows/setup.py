"""Create or validate an independent Windows Python 3.12 release environment."""
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
from common import ROOT, PYTHON, LOCK, normalized_pins, verify_manifest, shortcut

def run(*args):
    subprocess.run([str(a) for a in args], cwd=ROOT, check=True)

def main():
    if os.name != "nt" or sys.version_info[:2] != (3,12) or struct.calcsize("P") != 8:
        raise RuntimeError("Requires Windows x64 and 64-bit Python 3.12.")
    verify_manifest()
    pins = normalized_pins(LOCK)
    if PYTHON.exists():
        print("Existing release environment detected; checking it without reinstalling packages.")
    else:
        print("Creating .venv_release; packages download from PyPI and the CPU PyTorch index.")
        run(sys.executable, "-m", "venv", ROOT / ".venv_release")
        with tempfile.TemporaryDirectory() as tmp:
            req = Path(tmp) / "requirements.txt"
            req.write_text("\n".join(f"{k}=={v}" for k,v in sorted(pins.items()) if k not in ("torch","pip"))+"\n", encoding="utf-8")
            run(PYTHON,"-m","pip","--isolated","install","--index-url","https://pypi.org/simple","--only-binary=:all:","-r",req)
            run(PYTHON,"-m","pip","--isolated","install","--index-url","https://download.pytorch.org/whl/cpu","--only-binary=:all:","--no-deps","torch=="+pins["torch"])
    run(PYTHON,"-m","pip","check")
    required = {k:v for k,v in pins.items() if k != "pip"}
    run(PYTHON,"-c", "import importlib.metadata as m, re, sys; wanted="+repr(required)+"; actual={re.sub(r'[-_.]+','-',d.metadata['Name']).lower():d.version for d in m.distributions()}; mismatches=[(k,v,actual.get(k)) for k,v in wanted.items() if actual.get(k)!=v]; print('Version differences:',mismatches); sys.exit(bool(mismatches))")
    run(PYTHON,"-c","import torch, numpy, cv2, mediapipe, PySide6.QtCore, PySide6.QtQml, PySide6.QtQuick, pandas, sklearn, reportlab, psutil; assert torch.version.cuda is None; assert hasattr(mediapipe,'solutions'); print('Runtime imports passed')")
    shortcut()
    print("Installation validated. Supply the trusted checkpoint at outputs/optimized/v2/full_best.pt before launching.")
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print("Installation stopped:",exc,file=sys.stderr)
        sys.exit(1)
