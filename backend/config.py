"""Settings for the kiosk backend. Change values here, not inside other files."""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

FRONTEND_DIR = BASE_DIR / "frontend"
DATABASE_PATH = BASE_DIR / "database" / "kiosk.db"
SCHEMA_PATH = BASE_DIR / "database" / "schema.sql"
SAMPLE_DATA_DIR = BASE_DIR / "sample_data"
UPLOAD_DIR = BASE_DIR / "uploads"

# The kiosk has no login. It always serves this one demo account.
DEFAULT_ACCOUNT_NUMBER = "123456784821"

# Printer simulation (no real hardware yet)
PRINT_DELAY_SECONDS = 1.5

# Upload rules (used by the scan endpoints in Phase 5/6)
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB
ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg"}
