"""Core value types. No I/O."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class User:
    id: str
    name: str


@dataclass(frozen=True)
class Item:
    id: str
    type: str
    name: str
    series_id: str | None = None
    series_name: str | None = None
    runtime: float | None = None
    season: int | None = None
    episode: int | None = None
    year: int | None = None
    genres: tuple[str, ...] = ()
    people: tuple[tuple[str, str, str, str], ...] = ()
    resolved: bool = True


@dataclass(frozen=True)
class Play:
    at: datetime
    user_id: str
    item_id: str
    item_type: str
    item_name: str
    client: str
    device: str
    seconds: float
    runtime: float | None = None


@dataclass
class Viewing:
    user_id: str
    item_id: str
    item_type: str
    item_name: str
    first: datetime
    seconds: float
    rows: int
