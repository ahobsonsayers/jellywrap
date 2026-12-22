from datetime import UTC, datetime, timedelta

import pytest

from jellywrap.model import Play
from jellywrap.viewings import group_viewings

START = datetime(2026, 1, 1, tzinfo=UTC)
RUNTIME = 42 * 60


def play(seconds: float, offset: timedelta = timedelta(0), runtime=RUNTIME, item_type="Episode") -> Play:
    return Play(
        at=START + offset,
        user_id="u1",
        item_id="ep",
        item_type=item_type,
        item_name="Show - s01e01 - Title",
        client="Kodi",
        device="Xbox",
        seconds=seconds,
        runtime=runtime,
    )


def test_negative_duration_clamps_to_zero():
    assert group_viewings([play(-5)])[0].seconds == 0


@pytest.mark.parametrize(
    "plays, expected",
    [
        ([play(100 * 60)], RUNTIME * 1.02),
        ([play(13 * 60), play(42 * 60, timedelta(minutes=20))], RUNTIME * 1.02),
        ([play(99_999, runtime=None)], 4_200.0),
        ([play(99_999, runtime=None, item_type="Trailer")], 10_800.0),
    ],
)
def test_duration_is_capped_once_per_viewing(plays, expected):
    assert group_viewings(plays)[0].seconds == expected


@pytest.mark.parametrize("days, viewings", [(29, 1), (31, 2)])
def test_rows_split_at_thirty_days(days, viewings):
    assert len(group_viewings([play(60), play(60, timedelta(days=days))])) == viewings
