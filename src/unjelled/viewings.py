"""The viewing rule: what counts as one watch.

The Playback Reporting table writes a new row on every pause, seek and resume,
so a single evening with one film can produce eleven rows. Grouping them is the
difference between an honest total and a made-up one.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import timedelta

from .model import Play, Viewing

GAP_DAYS = 30
RUNTIME_TOLERANCE = 1.02
# Fallback when the item is no longer in the library: p95 runtime by type.
TYPE_CAP = {"Movie": 10_200.0, "Episode": 4_200.0}
DEFAULT_CAP = 10_800.0


def cap_for(item_type: str, runtime: float | None, caps: dict[str, float] | None = None) -> float:
    if runtime and runtime > 0:
        return runtime * RUNTIME_TOLERANCE
    return (caps or TYPE_CAP).get(item_type, DEFAULT_CAP)


def group_viewings(plays: list[Play], gap_days: int = GAP_DAYS) -> list[Viewing]:
    """Collapse raw rows into viewings.

    A viewing ends when the next row for the same person and item is `gap_days`
    or more after it, and its length is the sum of its rows, capped once at the
    item's runtime.
    """
    grouped: dict[tuple[str, str], list[Play]] = defaultdict(list)
    for play in plays:
        grouped[(play.user_id, play.item_id)].append(play)

    out: list[Viewing] = []
    for rows in grouped.values():
        rows.sort(key=lambda p: p.at)
        current: list[Play] = [rows[0]]
        for row in rows[1:]:
            if row.at - current[-1].at >= timedelta(days=gap_days):
                out.append(_to_viewing(current))
                current = [row]
            else:
                current.append(row)
        out.append(_to_viewing(current))

    out.sort(key=lambda v: v.first)
    return out


def _to_viewing(rows: list[Play]) -> Viewing:
    first = rows[0]
    total = sum(max(r.seconds, 0.0) for r in rows)
    capped = min(total, cap_for(first.item_type, first.runtime))
    return Viewing(
        user_id=first.user_id,
        item_id=first.item_id,
        item_type=first.item_type,
        item_name=first.item_name,
        first=first.at,
        seconds=capped,
        rows=len(rows),
    )
