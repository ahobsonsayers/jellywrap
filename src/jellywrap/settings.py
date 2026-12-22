"""Configuration. Environment only; nothing secret is ever stored by the app."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


class ConfigError(RuntimeError):
    pass


@dataclass(frozen=True)
class Settings:
    jellyfin_url: str
    jellyfin_key: str
    tmdb_key: str | None
    data_dir: Path
    tz: str

    @classmethod
    def from_env(cls) -> Settings:
        url = os.environ.get("JELLYWRAP_JELLYFIN_URL", "").rstrip("/")
        key = os.environ.get("JELLYWRAP_JELLYFIN_KEY", "")
        if not url or not key:
            raise ConfigError("JELLYWRAP_JELLYFIN_URL and JELLYWRAP_JELLYFIN_KEY must be set")
        return cls(
            jellyfin_url=url,
            jellyfin_key=key,
            tmdb_key=os.environ.get("JELLYWRAP_TMDB_KEY") or None,
            data_dir=Path(os.environ.get("JELLYWRAP_DATA_DIR", "data")),
            tz=os.environ.get("JELLYWRAP_TZ", "Europe/London"),
        )

    @property
    def db_path(self) -> Path:
        return self.data_dir / "cache.db"

    @property
    def image_dir(self) -> Path:
        return self.data_dir / "img"

    def ensure_dirs(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.image_dir.mkdir(parents=True, exist_ok=True)
