"""Jellyfin reads. Admin key required: the playback endpoints are elevation-only."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import UTC, datetime
from typing import Any

import httpx

from .model import Item, Play, User

PLAYBACK_SQL = (
    "select DateCreated, UserId, ItemId, ItemType, ItemName, ClientName, DeviceName, PlayDuration "
    "from PlaybackActivity order by DateCreated"
)
ITEM_FIELDS = "Genres,People,SeriesId,SeriesName,RunTimeTicks,IndexNumber,ParentIndexNumber,ProductionYear"
CHUNK = 100


class JellyfinError(RuntimeError):
    pass


class Jellyfin:
    def __init__(self, url: str, key: str, client: httpx.Client | None = None) -> None:
        self._client = client or httpx.Client(base_url=url.rstrip("/"), timeout=120)
        self._client.headers["Authorization"] = f'MediaBrowser Token="{key}"'

    def _get(self, path: str, **params: Any) -> Any:
        response = self._client.get(path, params=params)
        if response.status_code >= 400:
            raise JellyfinError(f"GET {path} -> {response.status_code}")
        return response.json()

    def server_name(self) -> str:
        return self._get("/System/Info").get("ServerName", "")

    def users(self) -> list[User]:
        return [User(id=u["Id"], name=u["Name"]) for u in self._get("/Users")]

    def playback(self) -> list[Play]:
        response = self._client.post(
            "/user_usage_stats/submit_custom_query",
            json={"CustomQueryString": PLAYBACK_SQL},
        )
        if response.status_code >= 400:
            raise JellyfinError(f"playback query -> {response.status_code}")
        body = response.json()
        columns = body["colums"]
        plays: list[Play] = []
        for row in body["results"]:
            record = dict(zip(columns, row))
            plays.append(
                Play(
                    at=_parse_utc(record["DateCreated"]),
                    user_id=record["UserId"],
                    item_id=record["ItemId"],
                    item_type=record["ItemType"],
                    item_name=record["ItemName"],
                    client=record.get("ClientName") or "Unknown",
                    device=record.get("DeviceName") or "",
                    seconds=float(record.get("PlayDuration") or 0),
                )
            )
        return plays

    def items(self, ids: Iterable[str]) -> dict[str, Item]:
        unique = sorted(set(ids))
        out: dict[str, Item] = {}
        for start in range(0, len(unique), CHUNK):
            chunk = unique[start : start + CHUNK]
            body = self._get("/Items", ids=",".join(chunk), fields=ITEM_FIELDS)
            for raw in body.get("Items", []):
                item = _to_item(raw)
                out[item.id] = item
        return out

    def find_series(self, name: str) -> str | None:
        body = self._get("/Items", searchTerm=name, IncludeItemTypes="Series", Limit=5, fields="Id")
        for raw in body.get("Items", []):
            if raw.get("Name", "").lower() == name.lower():
                return raw["Id"]
        return None

    def series_episodes(self, series_id: str) -> list[dict]:
        body = self._get(
            "/Items",
            ParentId=series_id,
            Recursive="true",
            IncludeItemTypes="Episode",
            Limit=2000,
            fields="IndexNumber,ParentIndexNumber",
        )
        return [
            {
                "id": raw["Id"],
                "season": raw["ParentIndexNumber"],
                "episode": raw["IndexNumber"],
                "title": raw.get("Name", ""),
            }
            for raw in body.get("Items", [])
            if raw.get("ParentIndexNumber") is not None and raw.get("IndexNumber") is not None
        ]

    def movies(self) -> list[dict[str, str]]:
        out: list[dict[str, str]] = []
        start = 0
        while True:
            body = self._get(
                "/Items",
                Recursive="true",
                IncludeItemTypes="Movie",
                Fields="",
                EnableImages="false",
                StartIndex=start,
                Limit=1000,
            )
            page = body.get("Items", [])
            out.extend({"id": raw["Id"], "name": raw.get("Name", "")} for raw in page)
            if len(page) < 1000:
                return out
            start += 1000

    def image(self, item_id: str, kind: str = "Primary", max_height: int = 800) -> bytes | None:
        response = self._client.get(f"/Items/{item_id}/Images/{kind}", params={"maxHeight": max_height})
        return response.content if response.status_code == 200 else None


def _parse_utc(value: str) -> datetime:
    clean = value.split(".")[0]
    return datetime.fromisoformat(clean).replace(tzinfo=UTC)


def _to_item(raw: dict[str, Any]) -> Item:
    ticks = raw.get("RunTimeTicks") or 0
    people = tuple(
        (p.get("Name", ""), p.get("Type", ""), p.get("Id", ""), p.get("Role", ""))
        for p in (raw.get("People") or [])
        if p.get("Name")
    )
    return Item(
        id=raw["Id"],
        type=raw.get("Type", ""),
        name=raw.get("Name", ""),
        series_id=raw.get("SeriesId"),
        series_name=raw.get("SeriesName"),
        runtime=ticks / 1e7 if ticks else None,
        season=raw.get("ParentIndexNumber"),
        episode=raw.get("IndexNumber"),
        year=raw.get("ProductionYear"),
        genres=tuple(raw.get("Genres") or ()),
        people=people,
        resolved=True,
    )
