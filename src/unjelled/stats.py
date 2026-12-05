"""Every number the cards show. Pure functions over the cache, plus one assembler."""

from __future__ import annotations

import json
import re
import statistics
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from .model import Item, Play, User, Viewing
from .store import Store
from .viewings import group_viewings

SESSION_GAP = timedelta(minutes=45)
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def mask(name: str) -> str:
    """First and last character, e.g. beth -> b***h."""
    if len(name) <= 2:
        return name[0] + "***"
    return f"{name[0]}***{name[-1]}"


def display_names(users: list[User], viewer_id: str) -> dict[str, str]:
    """Owner keeps their name; everyone else is masked, collisions suffixed."""
    out: dict[str, str] = {}
    used: Counter[str] = Counter()
    for user in sorted(users, key=lambda u: u.id):
        if user.id == viewer_id:
            out[user.id] = user.name
            continue
        base = mask(user.name)
        used[base] += 1
        out[user.id] = base if used[base] == 1 else f"{base}{used[base]}"
    return out


def period_bounds(period: str, tz: ZoneInfo) -> tuple[datetime | None, datetime | None]:
    if period in ("all", "", None):
        return None, None
    year = int(period)
    return datetime(year, 1, 1, tzinfo=tz), datetime(year + 1, 1, 1, tzinfo=tz)


def _in(dt: datetime, start: datetime | None, end: datetime | None) -> bool:
    return (not start or dt >= start) and (not end or dt < end)


class Frame:
    """Cache contents plus the derived viewings, ready for the card functions."""

    def __init__(self, store: Store, tz: ZoneInfo) -> None:
        self.tz = tz
        self.plays: list[Play] = store.plays()
        self.items: dict[str, Item] = store.items()
        self.users: list[User] = store.users()
        self.meta = store.meta()

        self.viewings: list[Viewing] = group_viewings(self.plays)
        # An episode is identified by where it sits in its series, not by its
        # ItemId, because a re-import gives the file a new one. The log writes the
        # show name itself and metadata writes SeriesName, so the two are folded
        # to one spelling or a single show splits into two rows.
        self.canonical_series: dict[str, str] = {}
        for item in self.items.values():
            if item.series_name:
                self.canonical_series.setdefault(item.series_name.lower(), item.series_name)
        for name in json.loads(self.meta.get("series_ids", "{}")):
            self.canonical_series.setdefault(name.lower(), name)
        # A name that maps to more than one series ("Ghosts" UK and US) cannot
        # resolve to either of them, or a re-import lands on the wrong show.
        ids_by_name: dict[str, set[str]] = defaultdict(set)
        for item in self.items.values():
            if item.series_name and item.series_id:
                ids_by_name[self.canonical(item.series_name)].add(item.series_id)
        for name, series_id in json.loads(self.meta.get("series_ids", "{}")).items():
            ids_by_name[self.canonical(name)].add(series_id)
        self.series_by_name = {name: next(iter(ids)) for name, ids in ids_by_name.items() if len(ids) == 1}
        # When a name is shared, the episode title breaks the tie: two shows called
        # "Ghosts" rarely use the same title at the same position.
        self.series_by_episode: dict[tuple[str, int, int, str], str] = {}
        for item in self.items.values():
            if item.series_name and item.series_id and item.season is not None and item.episode is not None:
                key = (self.canonical(item.series_name), item.season, item.episode, item.name.lower())
                self.series_by_episode.setdefault(key, item.series_id)
        for name, listing in json.loads(self.meta.get("shared_series", "{}")).items():
            for episode in listing:
                key = (self.canonical(name), episode["season"], episode["episode"], episode["title"].lower())
                self.series_by_episode.setdefault(key, episode["series_id"])
        self.movie_index: dict[str, str] = {}
        for item in self.items.values():
            if item.type == "Movie":
                self.movie_index[item.name.lower()] = item.id

    def canonical(self, name: str) -> str:
        return self.canonical_series.get(name.lower(), name)

    def series_of(self, item_id: str, fallback: str) -> tuple[str, str | None]:
        item = self.items.get(item_id)
        if item and item.series_id:
            return self.canonical(item.series_name or fallback), item.series_id
        match = EPISODE_NAME.match(fallback)
        name = match["series"] if match else fallback.split(" - ")[0]
        name = self.canonical(name)
        return name, self.series_by_name.get(name)

    def item(self, item_id: str) -> Item | None:
        return self.items.get(item_id)

    def episode_key(self, item_id: str, name: str) -> tuple[str, int, int] | None:
        item = self.items.get(item_id)
        if item and item.season is not None and item.episode is not None:
            return (item.series_id or self.canonical(item.series_name or name), item.season, item.episode)
        match = EPISODE_NAME.match(name)
        if not match:
            return None
        series = self.canonical(match["series"])
        season, episode = int(match["season"]), int(match["episode"])
        title = name[match.end() :].lstrip(" -").lower()
        resolved = self.series_by_name.get(series) or self.series_by_episode.get((series, season, episode, title))
        return (resolved or series, season, episode)

    def library_item(self, item_id: str, name: str) -> Item | None:
        """The item as it exists now, matching a re-imported film by name."""
        item = self.items.get(item_id)
        if item:
            return item
        return self.items.get(self.movie_index.get(name.lower(), ""))


def _hours(viewings: list[Viewing]) -> float:
    return sum(v.seconds for v in viewings) / 3600


def _sessions(viewings: list[Viewing], viewer_id: str) -> list[dict]:
    rows = sorted((v for v in viewings if v.user_id == viewer_id), key=lambda v: v.first)
    out: list[dict] = []
    current: dict | None = None
    for v in rows:
        end = v.first + timedelta(seconds=v.seconds)
        if current and (v.first - current["end"]) <= SESSION_GAP:
            current["end"] = max(current["end"], end)
            current["seconds"] += v.seconds
            current["items"].append(v)
        else:
            current = {"start": v.first, "end": end, "seconds": v.seconds, "items": [v]}
            out.append(current)
    return out


EPISODE_NAME = re.compile(r"^(?P<series>.+?) - s(?P<season>\d+)e(?P<episode>\d+)")


def wrapped(store: Store, viewer_id: str, period: str, tz_name: str = "Europe/London") -> dict:
    tz = ZoneInfo(tz_name)
    frame = Frame(store, tz)
    start, end = period_bounds(period, tz)
    viewings = [v for v in frame.viewings if _in(v.first, start, end)]
    mine = [v for v in viewings if v.user_id == viewer_id]
    names = display_names(frame.users, viewer_id)
    owner = names.get(viewer_id, "You")

    total_h = _hours(viewings)
    mine_h = _hours(mine)
    film_h = _hours([v for v in viewings if v.item_type == "Movie"])
    tv_h = total_h - film_h

    per_user = defaultdict(float)
    for v in viewings:
        per_user[v.user_id] += v.seconds
    leaders = sorted(per_user.items(), key=lambda kv: -kv[1])[:3]
    people = sum(1 for seconds in per_user.values() if seconds > 0)

    return {
        "user": {"id": viewer_id, "name": owner},
        "period": period,
        "server": frame.meta.get("server_name", ""),
        "cards": {
            "hero": _hero(frame, mine, mine_h, total_h, tz),
            "server": _server_card(total_h, film_h, tv_h, people, leaders, names),
            "cast": _cast(frame, mine),
            "genres": _genres(frame, mine, viewings),
            "shows": _my_shows(frame, mine),
            "films": _my_films(frame, mine),
            "all_films": _all_films(frame, viewings, names, viewer_id),
            "all_shows": _all_shows(frame, viewings, viewer_id),
            "leaders": _leaders(frame, mine, viewings, names, viewer_id),
            "sitting": _sitting(frame, viewings, viewer_id),
            "binge": _binge(frame, viewings, viewer_id),
            "clock": _clock(mine, viewings, tz),
            "roundup": {},
        },
    }


def _hero(frame: Frame, mine: list[Viewing], mine_h: float, total_h: float, tz: ZoneInfo) -> dict:
    months = [0.0] * 12
    for v in mine:
        months[v.first.astimezone(tz).month - 1] += v.seconds / 3600
    peak = max(range(12), key=lambda i: months[i]) if any(months) else None
    return {
        "hours": round(mine_h, 1),
        "days": round(mine_h / 24, 1),
        "share": round(mine_h / total_h, 4) if total_h else 0,
        "months": [round(m, 1) for m in months],
        "peak_month": MONTHS[peak] if peak is not None else None,
        "peak_hours": round(months[peak], 1) if peak is not None else 0,
        "viewings": len(mine),
    }


def _server_card(
    total_h: float, film_h: float, tv_h: float, people: int, leaders: list, names: dict
) -> dict:
    return {
        "hours": round(total_h),
        "film_hours": round(film_h),
        "tv_hours": round(tv_h),
        "people": people,
        "leaders": [{"name": names.get(uid, "?"), "hours": round(sec / 3600)} for uid, sec in leaders],
    }


def _cast(frame: Frame, mine: list[Viewing]) -> dict:
    actors: dict[str, set[str]] = defaultdict(set)
    directors: dict[str, set[str]] = defaultdict(set)
    for v in mine:
        item = frame.item(v.item_id)
        if not item:
            continue
        title = item.series_id or item.id
        for name, kind, _person, _role in item.people:
            if kind == "Actor":
                actors[name].add(title)
            elif kind == "Director":
                directors[name].add(title)
    ranked = sorted(actors.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    runner = sorted(directors.items(), key=lambda kv: (-len(kv[1]), kv[0]))[:1]
    posters: list[str] = []
    if ranked:
        for v in mine:
            item = frame.item(v.item_id)
            if not item:
                continue
            if any(n == ranked[0][0] for n, kind, _person, _role in item.people if kind == "Actor"):
                pid = item.series_id or item.id
                if pid not in posters:
                    posters.append(pid)
    return {
        "name": ranked[0][0] if ranked else None,
        "titles": len(ranked[0][1]) if ranked else 0,
        "posters": posters[:3],
        "runners": [{"name": n, "titles": len(t)} for n, t in ranked[1:3]],
        "director": runner[0][0] if runner else None,
    }


def _genres(frame: Frame, mine: list[Viewing], all_viewings: list[Viewing]) -> dict:
    def share(viewings: list[Viewing]) -> list[dict]:
        weight: dict[str, float] = defaultdict(float)
        for v in viewings:
            item = frame.item(v.item_id)
            if not item or not item.genres:
                continue
            each = v.seconds / len(item.genres)
            for g in item.genres:
                weight[g] += each
        total = sum(weight.values()) or 1
        return [
            {"name": g, "pct": round(100 * w / total, 1)}
            for g, w in sorted(weight.items(), key=lambda kv: -kv[1])[:6]
        ]

    return {"mine": share(mine), "all": share(all_viewings)}


def _my_shows(frame: Frame, mine: list[Viewing]) -> list[dict]:
    episodes: dict[str, set[str]] = defaultdict(set)
    series_ids: dict[str, str | None] = {}
    for v in mine:
        if v.item_type != "Episode":
            continue
        name, sid = frame.series_of(v.item_id, v.item_name)
        episodes[name].add(frame.episode_key(v.item_id, v.item_name) or v.item_id)
        if sid:
            series_ids[name] = sid
    return [
        {"name": name, "episodes": len(keys), "series_id": series_ids.get(name)}
        for name, keys in sorted(episodes.items(), key=lambda kv: -len(kv[1]))[:5]
    ]


def _my_films(frame: Frame, mine: list[Viewing]) -> dict:
    films: dict[str, dict] = {}
    for v in mine:
        if v.item_type != "Movie":
            continue
        item = frame.library_item(v.item_id, v.item_name)
        # Two live films can share a title ("Mean Girls"); only an unknown id
        # falls back to the name, so a re-import still reunites.
        key = item.id if item else v.item_name.lower()
        entry = films.setdefault(
            key,
            {"id": item.id if item else "", "name": item.name if item else v.item_name, "runtime": item.runtime if item else None, "best": 0.0, "spent": 0.0},
        )
        entry["best"] = max(entry["best"], v.seconds)
        entry["spent"] += v.seconds
    started = [f for f in films.values() if f["runtime"]]
    finished = sum(1 for f in started if f["best"] >= 0.85 * f["runtime"])
    top = sorted(films.values(), key=lambda f: -f["spent"])[:4]
    return {
        "started": len(started),
        "finished": finished,
        "unfinished": len(started) - finished,
        "top": [{"id": f["id"], "name": f["name"]} for f in top],
    }


def _all_films(frame: Frame, viewings: list[Viewing], names: dict, viewer_id: str) -> list[dict]:
    films: dict[str, dict] = {}
    for v in viewings:
        if v.item_type != "Movie":
            continue
        item = frame.library_item(v.item_id, v.item_name)
        key = item.id if item else v.item_name.lower()
        entry = films.setdefault(
            key,
            {"id": item.id if item else "", "name": item.name if item else v.item_name, "viewings": 0, "people": set(), "you": False},
        )
        entry["viewings"] += 1
        entry["people"].add(v.user_id)
        entry["you"] = entry["you"] or v.user_id == viewer_id
    ranked = sorted(films.values(), key=lambda f: -f["viewings"])[:5]
    return [
        {
            "id": f["id"],
            "name": f["name"],
            "viewings": f["viewings"],
            "people": len(f["people"]),
            "you": f["you"],
        }
        for f in ranked
    ]


def _all_shows(frame: Frame, viewings: list[Viewing], viewer_id: str) -> list[dict]:
    episodes: dict[str, set[str]] = defaultdict(set)
    people: dict[str, set[str]] = defaultdict(set)
    series_ids: dict[str, str | None] = {}
    for v in viewings:
        if v.item_type != "Episode":
            continue
        name, sid = frame.series_of(v.item_id, v.item_name)
        episodes[name].add(frame.episode_key(v.item_id, v.item_name) or v.item_id)
        people[name].add(v.user_id)
        if sid:
            series_ids[name] = sid
    ranked = sorted(people, key=lambda n: (-len(people[n]), -len(episodes[n])))[:5]
    out = []
    for name in ranked:
        out.append(
            {
                "name": name,
                "people": len(people[name]),
                "episodes": len(episodes[name]),
                "series_id": series_ids.get(name),
                "you_episodes": len(
                    {
                        frame.episode_key(v.item_id, v.item_name) or v.item_id
                        for v in viewings
                        if v.user_id == viewer_id
                        and v.item_type == "Episode"
                        and frame.series_of(v.item_id, v.item_name)[0] == name
                    }
                ),
            }
        )
    return out


def _leaders(frame: Frame, mine: list[Viewing], viewings: list[Viewing], names: dict, viewer_id: str) -> list[dict]:
    counts: dict[str, set] = defaultdict(set)
    for v in viewings:
        if v.item_type != "Episode":
            continue
        counts[v.user_id].add(frame.episode_key(v.item_id, v.item_name) or v.item_id)
    ranked = sorted(counts.items(), key=lambda kv: -len(kv[1]))[:5]
    return [
        {"name": names.get(uid, "?"), "episodes": len(ids), "you": uid == viewer_id}
        for uid, ids in ranked
    ]


def _sitting(frame: Frame, viewings: list[Viewing], viewer_id: str) -> dict:
    sessions = _sessions(viewings, viewer_id)
    minutes = sorted(s["seconds"] / 60 for s in sessions)
    buckets = [("<30m", 0, 30), ("30–60", 30, 60), ("1–2h", 60, 120), ("2–4h", 120, 240), ("4h+", 240, 1e9)]
    counts = [sum(1 for m in minutes if lo <= m < hi) for _label, lo, hi in buckets]
    return {
        "count": len(minutes),
        "median": round(statistics.median(minutes)) if minutes else 0,
        "buckets": [{"label": label, "count": c} for (label, _lo, _hi), c in zip(buckets, counts)],
        "longest": round(max(minutes) / 60, 1) if minutes else 0,
        "under_hour": sum(1 for m in minutes if m < 60),
        "over_four": sum(1 for m in minutes if m >= 240),
    }


def _binge(frame: Frame, viewings: list[Viewing], viewer_id: str) -> dict:
    best = {"episodes": 0, "series": None, "day": None}
    for session in _sessions(viewings, viewer_id):
        run, previous, series = 0, None, None
        for v in session["items"]:
            if v.item_type != "Episode":
                run, previous = 0, None
                continue
            item = frame.item(v.item_id)
            key = ((item.season or 0), (item.episode or 0)) if item else None
            name = item.series_name if item else v.item_name.split(" - ")[0]
            if previous and name == series and key and previous and key > previous:
                run += 1
            else:
                run, series = 1, name
            previous = key
            if run > best["episodes"]:
                best = {"episodes": run, "series": series, "day": v.first.date().isoformat()}
    return best


def _clock(mine: list[Viewing], viewings: list[Viewing], tz: ZoneInfo) -> dict:
    def by_hour(rows: list[Viewing]) -> list[float]:
        hours = [0.0] * 24
        for v in rows:
            hours[v.first.astimezone(tz).hour] += v.seconds / 60
        return [round(h) for h in hours]

    mine_hours = by_hour(mine)
    all_hours = by_hour(viewings)
    return {
        "mine": mine_hours,
        "all": all_hours,
        "peak": max(range(24), key=lambda i: mine_hours[i]) if any(mine_hours) else 0,
        "all_peak": max(range(24), key=lambda i: all_hours[i]) if any(all_hours) else 0,
    }
