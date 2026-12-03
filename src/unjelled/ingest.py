"""Ingest: Jellyfin -> local cache. Full replace, atomic."""

from __future__ import annotations

import json
import os
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from .jellyfin import Jellyfin
from .settings import Settings
from .store import Store
from .viewings import group_viewings

MIN_SERIES_EPISODES = 3


@dataclass
class IngestReport:
    plays: int
    viewings: int
    items: int
    unresolved: int
    series: int
    path: Path


def ingest(
    settings: Settings,
    jellyfin: Jellyfin | None = None,
    progress: Callable[[str], None] | None = None,
) -> IngestReport:
    say = progress or (lambda _m: None)
    jf = jellyfin or Jellyfin(settings.jellyfin_url, settings.jellyfin_key)
    settings.ensure_dirs()

    say("reading users")
    users = jf.users()
    say("reading playback history")
    plays = jf.playback()
    ids = {p.item_id for p in plays}
    say(f"reading metadata for {len(ids)} items")
    items = jf.items(ids)

    # Series totals for the shows cards, only for series watched enough to matter.
    by_series: dict[str, set[str]] = {}
    for item in items.values():
        if item.series_id:
            by_series.setdefault(item.series_id, set()).add(item.id)
    series_totals: dict[str, int] = {}
    for series_id, episodes in by_series.items():
        if len(episodes) >= MIN_SERIES_EPISODES:
            try:
                series_totals[series_id] = jf.episode_total(series_id)
            except Exception:  # noqa: BLE001, S112 - a missing series must not fail the ingest
                continue
    say(f"read {len(series_totals)} series totals")

    meta = {
        "ingested_at": datetime.now(UTC).isoformat(),
        "server_name": jf.server_name(),
        "series_totals": json.dumps(series_totals),
    }

    tmp = settings.db_path.with_name("cache.tmp.db")
    for suffix in ("", "-wal", "-shm"):
        Path(str(tmp) + suffix).unlink(missing_ok=True)
    store = Store(tmp)
    store.replace(plays, users, items, meta)
    for suffix in ("-wal", "-shm"):
        Path(str(settings.db_path) + suffix).unlink(missing_ok=True)
    os.replace(tmp, settings.db_path)

    unresolved = sum(1 for p in plays if p.item_id not in items)
    return IngestReport(
        plays=len(plays),
        viewings=len(group_viewings(plays)),
        items=len(items),
        unresolved=unresolved,
        series=len(series_totals),
        path=settings.db_path,
    )
