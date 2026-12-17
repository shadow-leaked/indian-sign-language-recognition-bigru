"""Shared utilities for the Windows source distribution."""
from pathlib import Path
import hashlib
import os
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PYTHON = ROOT / ".venv_release" / "Scripts" / "python.exe"
ICON = ROOT / "app/assets/branding/isl.ico"
EXPECTED_MODEL = "20ff29de187fb67eb5c0fe46676b295f1289bcf212988ea42ebba4f3c7a93bf0"
MODEL = ROOT / "outputs/optimized/v2/full_best.pt"
LOCK = ROOT / "requirements-release.txt"
SHA_RE = re.compile(r"[a-f0-9]{64}")
PIN_RE = re.compile(r"([A-Za-z0-9][A-Za-z0-9_.-]*)==([A-Za-z0-9][A-Za-z0-9.+!_-]*)")

def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def log_path(prefix):
    from datetime import datetime
    import uuid
    folder = ROOT / "logs"
    folder.mkdir(exist_ok=True)
    return folder / (prefix + "_" + datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:6] + ".txt")

def check_model():
    if not MODEL.is_file():
        raise RuntimeError("Trusted base checkpoint missing: outputs/optimized/v2/full_best.pt")
    if digest(MODEL) != EXPECTED_MODEL:
        raise RuntimeError("Base checkpoint SHA-256 mismatch. Do not disable the model integrity check.")

def normalized_pins(path):
    raw = path.read_bytes()
    text = raw.decode("utf-16") if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else raw.decode("utf-8-sig")
    pins = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        match = PIN_RE.fullmatch(line)
        if not match:
            raise ValueError("Unexpected requirement format; only exact name==version pins allowed")
        name, version = match.groups()
        key = re.sub(r"[-_.]+", "-", name).lower()
        if key in pins:
            raise ValueError("Duplicate dependency pin: " + key)
        pins[key] = version
    expected = {"torch":"2.14.1+cpu","numpy":"1.26.4","mediapipe":"0.10.21",
                "opencv-contrib-python":"4.11.0.86","pyside6-essentials":"6.12.1",
                "pyside6-addons":"6.12.1","protobuf":"4.25.9"}
    for name, version in expected.items():
        if pins.get(name) != version:
            raise ValueError("Unexpected release dependency: " + name)
    return pins

def shortcut(remove=False):
    if os.name != "nt":
        raise RuntimeError("Windows is required for shortcut creation")
    # Pass paths through environment, never interpolate them into PowerShell code.
    # No change to PowerShell execution policy or Windows protection settings.
    env = dict(os.environ, ISL_ROOT=str(ROOT), ISL_ICON=str(ICON))
    script = r'''
$ErrorActionPreference = 'Stop'
$desktop = [Environment]::GetFolderPath('Desktop')
$programs = [Environment]::GetFolderPath('Programs')
$w = New-Object -ComObject WScript.Shell
$target = Join-Path $env:ISL_ROOT '.venv_release\Scripts\pythonw.exe'
$launch = Join-Path $env:ISL_ROOT 'windows\launch.py'
foreach ($folder in @($desktop, $programs)) {
    if (-not (Test-Path -LiteralPath $folder -PathType Container)) { continue }
    $path = Join-Path $folder 'ISL Recognition.lnk'
    if (Test-Path -LiteralPath $path) {
        $old = $w.CreateShortcut($path)
        $oldTarget = $old.TargetPath
        $root = $env:ISL_ROOT.TrimEnd('\') + '\'
        if (-not $oldTarget.StartsWith($root, [StringComparison]::OrdinalIgnoreCase)) {
            Write-Warning "Existing shortcut belongs to another installation; leaving it intact: $path"
            continue
        }
    }
    ACTION
}
'''
    action = r'''if (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path; Write-Output "Removed: $path" }''' if remove else r'''
    if (-not (Test-Path -LiteralPath $target -PathType Leaf)) { throw "Missing pythonw.exe" }
    $s = $w.CreateShortcut($path)
    $s.TargetPath = $target
    $s.Arguments = '"' + $launch + '"'
    $s.WorkingDirectory = $env:ISL_ROOT
    $s.IconLocation = $env:ISL_ICON + ',0'
    $s.Description = 'ISL Recognition 2.0.0-alpha | Aribam Aditya Sharma'
    $s.Save()
    Write-Output "Shortcut: $path"
'''
    subprocess.run(["powershell.exe","-NoProfile","-NonInteractive","-Command",script.replace("ACTION",action)],env=env,check=True)

def verify_manifest():
    manifest = ROOT / "SHA256SUMS.txt"
    if not manifest.exists():
        return
    for line in manifest.read_text(encoding="utf-8").splitlines():
        checksum, name = line.split("  ", 1)
        rel = Path(name)
        if not SHA_RE.fullmatch(checksum) or rel.is_absolute() or ".." in rel.parts or ":" in name:
            raise ValueError("Invalid distribution manifest")
        path = (ROOT / rel).resolve()
        if not path.is_relative_to(ROOT.resolve()) or not path.is_file() or digest(path) != checksum:
            raise ValueError("Distribution file mismatch: " + name)
