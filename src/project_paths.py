from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
SILVER_DIR = PROJECT_ROOT / "data" / "silver"
GOLD_DIR = PROJECT_ROOT / "data" / "gold"
REJECTED_DIR = PROJECT_ROOT / "data" / "rejected"
OUTPUTS_DIR = PROJECT_ROOT / "outputs"
MODEL_DIR = OUTPUTS_DIR / "models"
REPORT_DIR = OUTPUTS_DIR / "reports"
CONFIG_PATH = PROJECT_ROOT / "configs" / "project_config.json"


def ensure_project_dirs():
    for path in [RAW_DIR, SILVER_DIR, GOLD_DIR, REJECTED_DIR, OUTPUTS_DIR, MODEL_DIR, REPORT_DIR]:
        path.mkdir(parents=True, exist_ok=True)

