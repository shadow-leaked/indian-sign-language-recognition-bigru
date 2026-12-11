from pathlib import Path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATASET_ROOT = PROJECT_ROOT / "datasets" / "INCLUDE"
PROCESSED_ROOT = PROJECT_ROOT / "processed" / "landmarks"
OUTPUT_ROOT = PROJECT_ROOT / "outputs" / "new_model"
PREVIOUS_MODEL_ROOT = PROJECT_ROOT / "backup" / "previous_model"