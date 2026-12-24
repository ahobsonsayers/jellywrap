"""SQLite cache. Full replace per ingest, so a failed run never half-updates."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from .model import Item, Play, User

SCHEMA = """
create table if not exists plays (
    id integer primary key autoincrement,
    at text not null,
    user_id text not null,
    item_id text not null,
    item_type text,
    item_name text,
    client text,
    device text,
    seconds real not null
);
create index if not exists plays_user on plays(user_id);
create index if not exists plays_at on plays(at);
create table if not exists users (id text primary key, name text not null);
create table if not exists items (
    id text primary key,
    type text,
    name text,
    series_id text,
    series_name text,
    runtime real,
    season integer,
    episode integer,
    year integer,
    genres text,
    people text,
    resolved integer not null default 0
);
create table if not exists meta (key text primary key, value text);
"""


class Store:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._conn() as conn:
            conn.executescript(SCHEMA)
            # A cache from before release years were stored gains the column.
            cols = {r["name"] for r in conn.execute("pragma table_info(items)")}
            if "year" not in cols:
                conn.execute("alter table items add column year integer")

    @contextmanager
    def _conn(self):
        # Closed explicitly: an open connection keeps its pages in a -wal file
        # that would not follow the database when ingest renames it.
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def replace(self, plays: list[Play], users: list[User], items: dict[str, Item], meta: dict[str, str]) -> None:
        with self._conn() as conn:
            conn.execute("delete from plays")
            conn.execute("delete from users")
            conn.execute("delete from items")
            conn.execute("delete from meta")
            conn.executemany(
                "insert into plays (at,user_id,item_id,item_type,item_name,client,device,seconds) "
                "values (?,?,?,?,?,?,?,?)",
                [
                    (p.at.isoformat(), p.user_id, p.item_id, p.item_type, p.item_name, p.client, p.device, p.seconds)
                    for p in plays
                ],
            )
            conn.executemany("insert into users (id,name) values (?,?)", [(u.id, u.name) for u in users])
            conn.executemany(
                "insert into items (id,type,name,series_id,series_name,runtime,season,episode,year,genres,people,resolved) "
                "values (?,?,?,?,?,?,?,?,?,?,?,?)",
                [
                    (
                        i.id,
                        i.type,
                        i.name,
                        i.series_id,
                        i.series_name,
                        i.runtime,
                        i.season,
                        i.episode,
                        i.year,
                        json.dumps(list(i.genres)),
                        json.dumps(list(i.people)),
                        1 if i.resolved else 0,
                    )
                    for i in items.values()
                ],
            )
            conn.executemany("insert into meta (key,value) values (?,?)", list(meta.items()))

    def plays(self) -> list[Play]:
        with self._conn() as conn:
            rows = conn.execute("select * from plays order by at").fetchall()
        items = self.items()
        out: list[Play] = []
        for row in rows:
            item = items.get(row["item_id"])
            out.append(
                Play(
                    at=datetime.fromisoformat(row["at"]),
                    user_id=row["user_id"],
                    item_id=row["item_id"],
                    item_type=row["item_type"],
                    item_name=row["item_name"],
                    client=row["client"],
                    device=row["device"],
                    seconds=row["seconds"],
                    runtime=item.runtime if item else None,
                )
            )
        return out

    def users(self) -> list[User]:
        with self._conn() as conn:
            rows = conn.execute("select id,name from users order by name").fetchall()
        return [User(id=r["id"], name=r["name"]) for r in rows]

    def items(self) -> dict[str, Item]:
        with self._conn() as conn:
            rows = conn.execute("select * from items").fetchall()
        return {
            r["id"]: Item(
                id=r["id"],
                type=r["type"] or "",
                name=r["name"] or "",
                series_id=r["series_id"],
                series_name=r["series_name"],
                runtime=r["runtime"],
                season=r["season"],
                episode=r["episode"],
                year=r["year"],
                genres=tuple(json.loads(r["genres"] or "[]")),
                people=tuple(
                    (p[0], p[1], p[2] if len(p) > 2 else "", p[3] if len(p) > 3 else "")
                    for p in json.loads(r["people"] or "[]")
                ),
                resolved=bool(r["resolved"]),
            )
            for r in rows
        }

    def meta(self) -> dict[str, str]:
        with self._conn() as conn:
            rows = conn.execute("select key,value from meta").fetchall()
        return {r["key"]: r["value"] for r in rows}
