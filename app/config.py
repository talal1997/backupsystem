from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Config:
    # Flask
    SECRET_KEY: str = os.environ.get("FLASK_SECRET_KEY", "dev-only-change-me")

    # Master password used to derive encryption key.
    # Для курсовой/демо можно не задавать env — будет dev-значение по умолчанию.
    BACKUP_MASTER_PASSWORD: str = os.environ.get("BACKUP_MASTER_PASSWORD", "dev-master-password-change-me")

    # Data paths (inside project)
    BASE_DIR: Path = Path(__file__).resolve().parents[1]
    DATA_DIR: Path = BASE_DIR / "data"
    STORAGE_DIR: Path = DATA_DIR / "storage"
    DB_PATH: Path = DATA_DIR / "db" / "backupsystem.sqlite3"


