from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from jellywrap.model import Play, User
from jellywrap.stats import Frame, alias_name, display_names, wrapped
from jellywrap.store import Store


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


def test_film_reimported_under_a_new_id_is_still_yours(tmp_path):
    from jellywrap.model import Item

    store = Store(tmp_path / "f.db")
    library = Item("new", "Movie", "Superman", runtime=7200)
    plays = [Play(datetime(2026, 3, 1, tzinfo=UTC), "u1", "old", "Movie", "Superman", "Kodi", "TV", 7000, None)]
    store.replace(plays, [User("u1", "alex")], {"new": library}, {})
    films = wrapped(store, "u1", "2026")["cards"]["all_films"]
    assert films[0]["name"] == "Superman"
    assert films[0]["you"] is True


def test_specials_with_season_zero_keep_a_key(tmp_path):
    from jellywrap.model import Item

    store = Store(tmp_path / "s.db")
    library = Item(
        "spec", "Episode", "Heart of Archness (2)", series_id="s1", series_name="Archer", season=0, episode=5
    )
    store.replace([], [User("u1", "alex")], {"spec": library}, {})
    frame = Frame(store, ZoneInfo("Europe/London"))
    assert frame.episode_key("spec", "Heart of Archness (2)") == ("s1", 0, 5)


def test_a_series_name_containing_a_dash_does_not_split(tmp_path):
    store = make_store(tmp_path, ["Star Wars: Maul - Shadow Lord - s01e02 - Title"])
    frame = Frame(store, ZoneInfo("Europe/London"))
    key = frame.episode_key("old0", "Star Wars: Maul - Shadow Lord - s01e02 - Title")
    assert key == ("Star Wars: Maul - Shadow Lord", 1, 2)


def test_two_live_films_with_the_same_title_stay_two(tmp_path):
    from jellywrap.model import Item

    store = Store(tmp_path / "d.db")
    library = {
        "a": Item("a", "Movie", "Mean Girls", runtime=5800),
        "b": Item("b", "Movie", "Mean Girls", runtime=6700),
    }
    plays = [
        Play(datetime(2026, 3, 1, tzinfo=UTC), "u1", "a", "Movie", "Mean Girls", "Kodi", "TV", 5800, 5800),
        Play(datetime(2026, 4, 1, tzinfo=UTC), "u1", "b", "Movie", "Mean Girls", "Kodi", "TV", 6700, 6700),
    ]
    store.replace(plays, [User("u1", "alex")], library, {})
    films = wrapped(store, "u1", "2026")["cards"]["films"]
    assert films["started"] == 2
    assert films["finished"] == 2


def test_two_series_with_the_same_name_keep_separate_keys(tmp_path):
    from jellywrap.model import Item

    store = Store(tmp_path / "g.db")
    library = {
        "a": Item("a", "Episode", "Pilot", series_id="uk", series_name="Ghosts", season=1, episode=1),
        "b": Item("b", "Episode", "Pilot", series_id="us", series_name="Ghosts", season=1, episode=1),
    }
    store.replace([], [User("u1", "alex")], library, {})
    frame = Frame(store, ZoneInfo("Europe/London"))
    assert frame.episode_key("a", "Pilot") != frame.episode_key("b", "Pilot")


def test_a_name_shared_by_two_series_does_not_resolve_to_the_wrong_one(tmp_path):
    from jellywrap.model import Item

    store = Store(tmp_path / "h.db")
    library = {
        "a": Item("a", "Episode", "Pilot", series_id="uk", series_name="Ghosts", season=1, episode=1),
        "b": Item("b", "Episode", "Pilot", series_id="us", series_name="Ghosts", season=1, episode=1),
    }
    store.replace([], [User("u1", "alex")], library, {})
    frame = Frame(store, ZoneInfo("Europe/London"))
    assert "Ghosts" not in frame.series_by_name
    assert frame.episode_key("dead", "Ghosts - s01e03 - Happy Death Day") == ("Ghosts", 1, 3)


def test_one_film_watched_under_two_retired_ids_counts_once(tmp_path):
    store = Store(tmp_path / "r.db")
    plays = [
        Play(datetime(2026, 3, 1, tzinfo=UTC), "u1", "old1", "Movie", "Flow", "Kodi", "TV", 5000, None),
        Play(datetime(2026, 4, 1, tzinfo=UTC), "u1", "old2", "Movie", "Flow", "Kodi", "TV", 5000, None),
    ]
    store.replace(plays, [User("u1", "alex")], {}, {})
    films = wrapped(store, "u1", "2026")["cards"]["all_films"]
    assert len(films) == 1
    assert films[0]["people"] == 1


def test_reimport_of_an_ambiguous_show_uses_the_episode_title_to_resolve(tmp_path):
    from jellywrap.model import Item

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


def test_all_films_keeps_a_title_for_an_unknown_id(tmp_path):
    store = Store(tmp_path / "j.db")
    plays = [Play(datetime(2026, 3, 1, tzinfo=UTC), "u1", "gone", "Movie", "The Invite", "Kodi", "TV", 5000, None)]
    store.replace(plays, [User("u1", "alex")], {}, {})
    films = wrapped(store, "u1", "2026")["cards"]["all_films"]
    assert films[0]["name"] == "The Invite"
    assert films[0]["id"] == ""


def test_rank_shows_five_then_the_viewer_below_them(tmp_path):
    from jellywrap.stats import _rank

    scores = {"a": 100, "b": 90, "c": 80, "d": 70, "e": 60, "f": 50}
    fifth = _rank(scores, {"e": "alex"}, "e")
    assert [r["value"] for r in fifth["top"]] == [100, 90, 80, 70, 60]
    assert fifth["me"] is None
    sixth = _rank(scores, {"f": "alex"}, "f")
    assert [r["value"] for r in sixth["top"]] == [100, 90, 80, 70, 60]
    assert sixth["me"] == {"name": "alex", "value": 50, "you": True, "rank": 6}


def test_genre_widths_fill_the_card_even_when_the_tail_is_cut(tmp_path):
    from jellywrap.model import Item

    store = Store(tmp_path / "g.db")
    item = Item("e1", "Movie", "Seven", runtime=7200, genres=("A", "B", "C", "D", "E", "F", "G"))
    plays = [Play(datetime(2026, 3, 1, tzinfo=UTC), "u1", "e1", "Movie", "Seven", "Kodi", "TV", 3600, 7200)]
    store.replace(plays, [User("u1", "alex")], {"e1": item}, {})
    genres = wrapped(store, "u1", "2026")["cards"]["genres"]["mine"]
    assert len(genres) == 6
    assert abs(sum(g["width"] for g in genres) - 100) < 0.5
    assert genres[0]["pct"] < 20


def test_roundup_counts_films_shows_and_episodes(tmp_path):
    from jellywrap.model import Item

    store = Store(tmp_path / "r.db")
    library = {
        "e1": Item("e1", "Episode", "Pilot", series_id="s1", series_name="Girls", season=1, episode=1),
        "e2": Item("e2", "Episode", "Panic", series_id="s1", series_name="Girls", season=1, episode=2),
        "m1": Item("m1", "Movie", "Flow", runtime=5400),
    }
    plays = [
        Play(
            datetime(2026, 3, 1, tzinfo=UTC), "u1", "e1", "Episode", "Girls - s01e01 - Pilot", "Kodi", "TV", 1800, 2400
        ),
        Play(
            datetime(2026, 3, 2, tzinfo=UTC), "u1", "e2", "Episode", "Girls - s01e02 - Panic", "Kodi", "TV", 1800, 2400
        ),
        Play(datetime(2026, 3, 3, tzinfo=UTC), "u1", "m1", "Movie", "Flow", "Kodi", "TV", 5400, 5400),
        Play(datetime(2026, 3, 4, tzinfo=UTC), "u1", "m1", "Movie", "Flow", "Kodi", "TV", 5400, 5400),
    ]
    store.replace(plays, [User("u1", "alex")], library, {})
    roundup = wrapped(store, "u1", "2026")["cards"]["roundup"]
    assert (roundup["films"], roundup["shows"], roundup["episodes"]) == (1, 1, 2)
    assert roundup["hours"] == 3 and roundup["days"] == 0.1


def test_a_retired_film_gets_the_poster_found_by_title(tmp_path):
    import json

    store = Store(tmp_path / "p.db")
    plays = [Play(datetime(2026, 3, 1, tzinfo=UTC), "u1", "gone", "Movie", "The Invite", "Kodi", "TV", 5000, 5400)]
    store.replace(plays, [User("u1", "alex")], {}, {"film_ids": json.dumps({"the invite": "live"})})
    films = wrapped(store, "u1", "2026")["cards"]["all_films"]
    assert films[0]["id"] == "live"
    assert films[0]["name"] == "The Invite"


def test_all_shows_counts_every_play_and_every_distinct_episode(tmp_path):
    from jellywrap.model import Item

    store = Store(tmp_path / "k.db")
    library = {
        "e1": Item("e1", "Episode", "Pilot", series_id="s1", series_name="Ghosts", season=1, episode=1),
        "e2": Item("e2", "Episode", "Second", series_id="s1", series_name="Ghosts", season=1, episode=2),
    }
    plays = [
        Play(datetime(2026, 3, 1, tzinfo=UTC), "u1", "e1", "Episode", "Pilot", "Kodi", "TV", 1400, None),
        Play(datetime(2026, 3, 2, tzinfo=UTC), "u2", "e1", "Episode", "Pilot", "Kodi", "TV", 1400, None),
        Play(datetime(2026, 3, 3, tzinfo=UTC), "u1", "e2", "Episode", "Second", "Kodi", "TV", 1400, None),
    ]
    store.replace(plays, [User("u1", "alex"), User("u2", "beth")], library, {})
    shows = wrapped(store, "u1", "2026")["cards"]["all_shows"]
    assert shows[0]["episodes"] == 2
    assert shows[0]["plays"] == 3


def test_streak_counts_days_and_the_longest_run(tmp_path):
    store = Store(tmp_path / "k.db")
    plays = [
        Play(datetime(2026, 3, day, tzinfo=UTC), "u1", f"m{day}", "Movie", f"Film {day}", "Kodi", "TV", 3600, None)
        for day in (1, 2, 3, 7)
    ]
    store.replace(plays, [User("u1", "alex")], {}, {})
    streak = wrapped(store, "u1", "2026")["cards"]["streak"]
    assert streak["days"] == 4
    assert streak["longest"] == 3
    assert streak["first"] == "2026-03-01"
    assert streak["last"] == "2026-03-07"


def test_age_names_the_average_release_year(tmp_path):
    from jellywrap.model import Item

    store = Store(tmp_path / "l.db")
    library = {
        "a": Item("a", "Movie", "Old", runtime=6000, year=1962),
        "b": Item("b", "Movie", "New", runtime=6000, year=2004),
    }
    plays = [
        Play(datetime(2026, 3, 1, tzinfo=UTC), "u1", "a", "Movie", "Old", "Kodi", "TV", 6000, None),
        Play(datetime(2026, 3, 2, tzinfo=UTC), "u1", "b", "Movie", "New", "Kodi", "TV", 6000, None),
        Play(datetime(2026, 3, 4, tzinfo=UTC), "u1", "b", "Movie", "New", "Kodi", "TV", 6000, None),
    ]
    store.replace(plays, [User("u1", "alex")], library, {})
    age = wrapped(store, "u1", "2026")["cards"]["age"]
    assert age["year"] == 1983
    assert age["age"] == 100
    assert age["label"] == "The Old Timer"


def test_twin_names_the_closest_viewer_and_what_you_share(tmp_path):
    from jellywrap.model import Item

    store = Store(tmp_path / "m.db")
    library = {
        "a": Item("a", "Movie", "Heat", runtime=6000),
        "b": Item("b", "Movie", "Alien", runtime=6000),
    }
    plays = [
        Play(datetime(2026, 3, 1, tzinfo=UTC), "u1", "a", "Movie", "Heat", "Kodi", "TV", 6000, None),
        Play(datetime(2026, 3, 1, tzinfo=UTC), "u2", "a", "Movie", "Heat", "Kodi", "TV", 6000, None),
        Play(datetime(2026, 3, 1, tzinfo=UTC), "u2", "b", "Movie", "Alien", "Kodi", "TV", 6000, None),
        Play(datetime(2026, 3, 1, tzinfo=UTC), "u3", "b", "Movie", "Alien", "Kodi", "TV", 6000, None),
    ]
    store.replace(plays, [User("u1", "alex"), User("u2", "beth"), User("u3", "cara")], library, {})
    twin = wrapped(store, "u1", "2026")["cards"]["twin"]
    assert twin["shared"] == 1
    assert twin["examples"] == ["Heat"]


def test_bookends_are_the_first_film_and_the_first_show(tmp_path):
    from jellywrap.model import Item

    store = Store(tmp_path / "n.db")
    library = {
        "a": Item("a", "Movie", "Heat", runtime=6000),
        "b": Item("b", "Movie", "Alien", runtime=6000),
        "e": Item("e", "Episode", "Pilot", series_id="s1", series_name="Ghosts", season=1, episode=1, runtime=1800),
    }
    plays = [
        Play(datetime(2026, 2, 1, tzinfo=UTC), "u1", "a", "Movie", "Heat", "Kodi", "TV", 6000, None),
        Play(datetime(2026, 9, 1, tzinfo=UTC), "u1", "b", "Movie", "Alien", "Kodi", "TV", 6000, None),
        Play(
            datetime(2026, 1, 3, tzinfo=UTC), "u1", "e", "Episode", "Ghosts - s01e01 - Pilot", "Kodi", "TV", 1800, None
        ),
    ]
    store.replace(plays, [User("u1", "alex")], library, {})
    ends = wrapped(store, "u1", "2026")["cards"]["bookends"]
    assert ends["film"]["name"] == "Heat"
    assert ends["film"]["at"] == "2026-02-01"
    assert ends["show"]["name"] == "Ghosts"
    assert ends["show"]["at"] == "2026-01-03"


def test_display_names_gives_stable_two_word_aliases():
    users = [User("u1", "alex"), User("u2", "beth")]
    names = display_names(users, "u1")
    alias = names["u2"]
    assert names["u1"] == "alex"
    assert alias == alias_name("u2")
    assert alias == display_names(list(reversed(users)), "u1")["u2"]
    first, last = alias.split(" ")
    assert first[0].isupper()
    assert last[0].isupper()


def test_display_names_resolves_alias_collisions():
    users = [User("u24", "alex"), User("u372", "beth"), User("owner", "Owner")]
    assert alias_name("u24") == alias_name("u372")
    names = display_names(users, "owner")
    assert names["u24"] != names["u372"]
    assert names == display_names(list(reversed(users)), "owner")


def test_wrapped_shows_other_users_under_aliases(tmp_path):
    store = Store(tmp_path / "alias.db")
    plays = [
        Play(datetime(2026, 3, 1, tzinfo=UTC), "u1", "a", "Movie", "Mine", "Kodi", "TV", 3600, 3600),
        Play(datetime(2026, 3, 2, tzinfo=UTC), "u2", "b", "Movie", "Theirs", "Kodi", "TV", 3600, 3600),
    ]
    store.replace(plays, [User("u1", "alex"), User("u2", "beth")], {}, {})
    cards = wrapped(store, "u1", "2026")["cards"]
    names = {row["name"] for row in cards["server"]["leaders"]}
    assert cards["server"]["people"] == 2
    assert alias_name("u2") in names
    assert "beth" not in names


def test_character_matches_the_age_band(tmp_path):
    from jellywrap.model import Item

    store = Store(tmp_path / "ch.db")
    plays = [
        Play(datetime(2026, 3, 1, tzinfo=UTC), "u1", "m1", "Movie", "Old Film", "Kodi", "TV", 7200, None),
    ]
    store.replace(plays, [User("u1", "alex")], {"m1": Item("m1", "Movie", "Old Film", year=1950)}, {})
    cards = wrapped(store, "u1", "2026")["cards"]
    assert cards["age"]["label"] == "The Old Timer"
    assert cards["character"]["name"] in {"Carl Fredricksen", "Logan Roy", "Violet Crawley"}
    assert cards["character"]["show"] in {"Up", "Succession", "Downton Abbey"}


def test_age_counts_a_film_logged_under_a_retired_id(tmp_path):
    from jellywrap.model import Item

    store = Store(tmp_path / "ag.db")
    plays = [
        Play(datetime(2026, 3, 1, tzinfo=UTC), "u1", "old1", "Movie", "Heat", "Kodi", "TV", 3600, None),
    ]
    store.replace(plays, [User("u1", "alex")], {"live1": Item("live1", "Movie", "Heat", year=1962)}, {})
    assert wrapped(store, "u1", "2026")["cards"]["age"]["year"] == 1962


def test_the_split_always_adds_up(tmp_path):
    from jellywrap.model import Item

    store = Store(tmp_path / "s.db")
    library = {
        "f1": Item("f1", "Movie", "Flow", runtime=6000),
        "e1": Item("e1", "Episode", "Pilot", series_id="s1", series_name="Girls", season=1, episode=1),
    }
    plays = [
        Play(datetime(2026, 3, 1, tzinfo=UTC), "u1", "f1", "Movie", "Flow", "Kodi", "TV", 5760, 6000),
        Play(
            datetime(2026, 3, 2, tzinfo=UTC), "u1", "e1", "Episode", "Girls - s01e01 - Pilot", "Kodi", "TV", 5760, 6000
        ),
    ]
    store.replace(plays, [User("u1", "alex")], library, {})
    cards = wrapped(store, "u1", "2026")["cards"]

    films = cards["films"]
    assert (films["shows"], films["episodes"]) == (1, 1)
    assert films["top_shows"] == [{"id": "s1", "name": "Girls", "episodes": 1}]

    assert round(cards["hero"]["film_hours"] + cards["hero"]["tv_hours"], 1) == cards["hero"]["hours"]
    assert cards["server"]["film_hours"] + cards["server"]["tv_hours"] == cards["server"]["hours"]
