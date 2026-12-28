from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

DATA_DIR = Path(os.getenv("BEBRA_DATA_DIR", PROJECT_ROOT / "data")).resolve()
SKINS_DIR = DATA_DIR / "skins"
DATABASE_PATH = DATA_DIR / "skins.sqlite3"
UPLOAD_TOKEN = os.getenv("BEBRA_UPLOAD_TOKEN", "")
MAX_SKIN_BYTES = 1024 * 1024
