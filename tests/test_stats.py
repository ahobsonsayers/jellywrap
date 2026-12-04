from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from unjelled.model import Play, User
from unjelled.stats import Frame, wrapped
from unjelled.store import Store


def make_store(tmp_path: Path, names: list[str]) -> Store:
    store = Store(tmp_path / "c.db")
    plays = [
        Play(datetime(2026, 3, 1, tzinfo=UTC), "u1", f"old{i}", "Episode", name, "Kodi", "TV", 1800, 2400)
        for i, name in enumerate(names)
    ]
    store.replace(plays, [User("u1", "alex")], {}, {})
    return store


def test_episode_key_comes_from_the_name_when_the_item_is_gone(tmp_path):
    store = make_store(tmp_path, ["Girls - s01e01 - Pilot"])
    frame = Frame(store, ZoneInfo("Europe/London"))
    assert frame.episode_key("old0", "Girls - s01e01 - Pilot") == ("Girls", 1, 1)


def test_reimported_episodes_are_counted_once_by_position(tmp_path):
    store = make_store(tmp_path, ["Girls - s01e01 - Pilot", "Girls - s01e01 - Pilot", "Girls - s01e02 - Vagina Panic"])
    cards = wrapped(store, "u1", "2026")["cards"]
    assert cards["shows"] == [{"name": "Girls", "episodes": 2, "series_id": None}]


def test_specials_with_season_zero_keep_a_key(tmp_path):
    from unjelled.model import Item

    store = Store(tmp_path / "s.db")
    library = Item("spec", "Episode", "Heart of Archness (2)", series_id="s1", series_name="Archer", season=0, episode=5)
    store.replace([], [User("u1", "alex")], {"spec": library}, {})
    frame = Frame(store, ZoneInfo("Europe/London"))
    assert frame.episode_key("spec", "Heart of Archness (2)") == ("s1", 0, 5)


def test_a_series_name_containing_a_dash_does_not_split(tmp_path):
    store = make_store(tmp_path, ["Star Wars: Maul - Shadow Lord - s01e02 - Title"])
    frame = Frame(store, ZoneInfo("Europe/London"))
    key = frame.episode_key("old0", "Star Wars: Maul - Shadow Lord - s01e02 - Title")
    assert key == ("Star Wars: Maul - Shadow Lord", 1, 2)


def test_two_series_with_the_same_name_keep_separate_keys(tmp_path):
    from unjelled.model import Item

    store = Store(tmp_path / "g.db")
    library = {
        "a": Item("a", "Episode", "Pilot", series_id="uk", series_name="Ghosts", season=1, episode=1),
        "b": Item("b", "Episode", "Pilot", series_id="us", series_name="Ghosts", season=1, episode=1),
    }
    store.replace([], [User("u1", "alex")], library, {})
    frame = Frame(store, ZoneInfo("Europe/London"))
    assert frame.episode_key("a", "Pilot") != frame.episode_key("b", "Pilot")


def test_a_name_shared_by_two_series_does_not_resolve_to_the_wrong_one(tmp_path):
    from unjelled.model import Item

    store = Store(tmp_path / "h.db")
    library = {
        "a": Item("a", "Episode", "Pilot", series_id="uk", series_name="Ghosts", season=1, episode=1),
        "b": Item("b", "Episode", "Pilot", series_id="us", series_name="Ghosts", season=1, episode=1),
    }
    store.replace([], [User("u1", "alex")], library, {})
    frame = Frame(store, ZoneInfo("Europe/London"))
    assert "Ghosts" not in frame.series_by_name
    assert frame.episode_key("dead", "Ghosts - s01e03 - Happy Death Day") == ("Ghosts", 1, 3)


def test_reimport_of_an_ambiguous_show_uses_the_episode_title_to_resolve(tmp_path):
    from unjelled.model import Item

    store = Store(tmp_path / "i.db")
    library = {
        "uk1": Item("uk1", "Episode", "Happy Death Day", series_id="uk", series_name="Ghosts", season=1, episode=3),
        "us1": Item("us1", "Episode", "Viking Funeral", series_id="us", series_name="Ghosts", season=1, episode=3),
    }
    store.replace([], [User("u1", "alex")], library, {})
    frame = Frame(store, ZoneInfo("Europe/London"))
    assert frame.episode_key("uk1", "Happy Death Day") == ("uk", 1, 3)
    assert frame.episode_key("dead", "Ghosts - s01e03 - Happy Death Day") == ("uk", 1, 3)
    assert frame.episode_key("dead", "Ghosts - s01e03 - Unknown Title") == ("Ghosts", 1, 3)
