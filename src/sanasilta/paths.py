"""Project-relative paths. Never hard-code absolute paths elsewhere."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = PROJECT_ROOT / "config.yaml"
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
WORK_DIR = DATA_DIR / "work"
TMP_DIR = DATA_DIR / "tmp"
MANIFEST_PATH = RAW_DIR / "MANIFEST.json"
DB_PATH = WORK_DIR / "sanasilta.sqlite"
DIST_DIR = PROJECT_ROOT / "dist"
REPORTS_DIR = PROJECT_ROOT / "reports"
TEMPLATES_DIR = PROJECT_ROOT / "templates"
STATIC_DIR = PROJECT_ROOT / "static"
CACHE_DIR = PROJECT_ROOT / ".cache"


def resolve(rel: str | Path) -> Path:
    """Resolve a config path relative to the project root."""
    p = Path(rel)
    return p if p.is_absolute() else PROJECT_ROOT / p
