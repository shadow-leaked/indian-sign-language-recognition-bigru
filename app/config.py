"""Portable paths and application configuration."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

APP_DIR = ROOT / "app"
QML_DIR = APP_DIR / "qml"
ASSETS_DIR = APP_DIR / "assets"

DATA_DIR = ROOT / "app_data"
DATABASE_DIR = DATA_DIR / "database"
FEEDBACK_DIR = DATA_DIR / "feedback"
MODEL_REGISTRY_DIR = DATA_DIR / "models"
REPORTS_DIR = DATA_DIR / "reports"
CACHE_DIR = DATA_DIR / "cache"

DATABASE_PATH = DATABASE_DIR / "isl_recognition.sqlite3"

BASE_MODEL_PATH = (
    ROOT / "outputs" / "optimized" / "v2" / "full_best.pt"
)

CAMERA_INDEX = 0
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480

SEQUENCE_LENGTH = 32
FEATURE_DIMENSIONS = 141

# Experimental threshold; calibration required.
CONFIDENCE_THRESHOLD = 0.75

DEFAULT_RECOGNITION_MODE = "manual"

SAVE_RAW_VIDEO = False
SAVE_RAW_IMAGES = False

FEEDBACK_CONSENT_REQUIRED = True
ADMIN_APPROVAL_REQUIRED = True
AUTOMATIC_MODEL_REPLACEMENT = False


def initialize_directories():
    for directory in (
        DATABASE_DIR,
        FEEDBACK_DIR,
        MODEL_REGISTRY_DIR,
        REPORTS_DIR,
        CACHE_DIR,
    ):
        directory.mkdir(parents=True, exist_ok=True)
