"""Ingest: Jellyfin -> local cache. Full replace, atomic."""

from __future__ import annotations

import json
import os
import re
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from .jellyfin import Jellyfin
from .settings import Settings
from .store import Store
from .viewings import group_viewings

EPISODE_NAME = re.compile(r"^(?P<series>.+?) - s(?P<season>\d+)e(?P<episode>\d+)")


@dataclass
class IngestReport:
    plays: int
    viewings: int
    items: int
    unresolved: int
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

    # A show whose every episode was re-imported has no resolved item to give it
    # an id, and without an id the card has no poster. Look those few up by name.
    known = {item.series_name for item in items.values() if item.series_name}
    orphans = {
        match["series"]
        for p in plays
        if p.item_type == "Episode" and (match := EPISODE_NAME.match(p.item_name))
    } - known
    series_ids = {}
    for name in sorted(orphans):
        try:
            series_id = jf.find_series(name)
        except Exception:  # noqa: BLE001, S112 - a poster is not worth failing the ingest
            continue
        if series_id:
            series_ids[name] = series_id
    say(f"looked up {len(series_ids)} series by name")

    # Only a name shared by two series needs help: the episode title tells a
    # re-imported file which of them it belongs to.
    ids_by_name: dict[str, set[str]] = {}
    for item in items.values():
        if item.series_name and item.series_id:
            ids_by_name.setdefault(item.series_name, set()).add(item.series_id)
    shared: dict[str, list[dict]] = {}
    for name, ids in ids_by_name.items():
        if len(ids) < 2:
            continue
        listing: list[dict] = []
        for series_id in sorted(ids):
            try:
                listing.extend({"series_id": series_id, **e} for e in jf.series_episodes(series_id))
            except Exception:  # noqa: BLE001, S112 - a poster tie-break is not worth failing the ingest
                continue
        shared[name] = listing
    say(f"read {len(shared)} ambiguous series")

    # A film re-imported under a new id keeps its old ItemId in the log, so the
    # only way back to its poster is the title. Two films can share one, and
    # then neither is safe to pick.
    retired = {p.item_name.lower(): p.item_name for p in plays if p.item_type == "Movie" and p.item_id not in items}
    film_ids: dict[str, str] = {}
    if retired:
        try:
            library = jf.movies()
        except Exception:  # noqa: BLE001 - a poster is not worth failing the ingest
            library = []
        seen = Counter(movie["name"].lower() for movie in library)
        film_ids = {
            movie["name"].lower(): movie["id"]
            for movie in library
            if seen[movie["name"].lower()] == 1 and movie["name"].lower() in retired
        }
    say(f"matched {len(film_ids)} retired films by title")

    meta = {
        "ingested_at": datetime.now(UTC).isoformat(),
        "server_name": jf.server_name(),
        "series_ids": json.dumps(series_ids),
        "shared_series": json.dumps(shared),
        "film_ids": json.dumps(film_ids),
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
        path=settings.db_path,
    )
