"""Every number the cards show. Pure functions over the cache, plus one assembler."""

from __future__ import annotations

import hashlib
import json
import re
import statistics
from collections import defaultdict
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from .model import Item, Play, User, Viewing
from .store import Store
from .viewings import group_viewings

SESSION_GAP = timedelta(minutes=45)
MONTHS_LONG = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]
ALIAS_ADJECTIVES = (
    "Amber",
    "Ancient",
    "Ardent",
    "Autumn",
    "Basking",
    "Bold",
    "Brave",
    "Breezy",
    "Bright",
    "Brisk",
    "Brooding",
    "Bubbly",
    "Calm",
    "Candid",
    "Carefree",
    "Cheerful",
    "Clever",
    "Cloudy",
    "Cobbled",
    "Comfy",
    "Cool",
    "Copper",
    "Coral",
    "Cosy",
    "Crafty",
    "Creamy",
    "Crisp",
    "Curious",
    "Dainty",
    "Dapper",
    "Daring",
    "Dazzling",
    "Deep",
    "Dewy",
    "Diligent",
    "Dotted",
    "Dreamy",
    "Drifting",
    "Dusky",
    "Dusty",
    "Eager",
    "Earnest",
    "Earthy",
    "Easy",
    "Ebony",
    "Elated",
    "Electric",
    "Elegant",
    "Ember",
    "Emerald",
    "Endless",
    "Energetic",
    "Epic",
    "Ethereal",
    "Even",
    "Fabled",
    "Faint",
    "Fair",
    "Faithful",
    "Fancy",
    "Fearless",
    "Feathery",
    "Festive",
    "Fiery",
    "Fine",
    "Fluffy",
    "Foggy",
    "Fond",
    "Forest",
    "Forgotten",
    "Fragrant",
    "Free",
    "Fresh",
    "Friendly",
    "Frosty",
    "Frugal",
    "Furry",
    "Fuzzy",
    "Gentle",
    "Gilded",
    "Glad",
    "Gleaming",
    "Glowing",
    "Golden",
    "Good",
    "Graceful",
    "Grand",
    "Grassy",
    "Great",
    "Green",
    "Gritty",
    "Groovy",
    "Growing",
    "Handy",
    "Happy",
    "Hardy",
    "Harmonic",
    "Hazy",
    "Hazel",
    "Hearty",
    "Heavenly",
    "Helpful",
    "Hidden",
    "Highland",
    "Hollow",
    "Honest",
    "Honey",
    "Hopeful",
    "Horizon",
    "Humble",
    "Humming",
    "Icy",
    "Idle",
    "Imperial",
    "Indigo",
    "Innocent",
    "Intrepid",
    "Iridescent",
    "Ivory",
    "Jade",
    "Jaunty",
    "Jolly",
    "Joyful",
    "Jubilant",
    "Keen",
    "Kindly",
    "Lacy",
    "Laughing",
    "Lavender",
    "Leafy",
    "Lean",
    "Lemon",
    "Lively",
    "Lofty",
    "Lonely",
    "Long",
    "Lucky",
    "Luminous",
    "Lunar",
    "Lush",
    "Magical",
    "Mellow",
    "Melodic",
    "Merry",
    "Mighty",
    "Mild",
    "Milky",
    "Mindful",
    "Minty",
    "Mirthful",
    "Misty",
    "Modern",
    "Modest",
    "Moonlit",
    "Morning",
    "Mossy",
    "Mountain",
    "Muted",
    "Mystic",
    "Nautical",
    "Neat",
    "Nested",
    "New",
    "Nimble",
    "Noble",
    "Noisy",
    "Northern",
    "Nurturing",
    "Oaky",
    "Ocean",
    "Olive",
    "Opal",
    "Open",
    "Orange",
    "Orchard",
    "Organic",
    "Original",
    "Outgoing",
    "Painted",
    "Patient",
    "Peaceful",
    "Peachy",
    "Pearl",
    "Pebbled",
    "Peppery",
    "Perky",
    "Petite",
    "Pine",
    "Pink",
    "Placid",
    "Playful",
    "Pleasant",
    "Plucky",
    "Polar",
    "Polished",
    "Polite",
    "Ponder",
    "Poppy",
    "Practical",
    "Precious",
    "Prim",
    "Prismatic",
    "Proud",
    "Puffy",
    "Punchy",
    "Pure",
    "Purple",
    "Quaint",
    "Quick",
    "Quiet",
    "Radiant",
    "Rainy",
    "Rapid",
    "Rare",
    "Raspberry",
    "Rational",
    "Raven",
    "Ready",
    "Red",
    "Refined",
    "Regal",
    "Relaxed",
    "Reliable",
    "Remote",
    "Restful",
    "Rich",
    "Ripe",
    "Rising",
    "Roaming",
    "Robust",
    "Rolling",
    "Rosy",
    "Round",
    "Royal",
    "Ruby",
    "Rugged",
    "Rustic",
    "Saffron",
    "Sage",
    "Sandy",
    "Sapphire",
    "Savory",
    "Scarlet",
    "Scenic",
    "Sea",
    "Seasonal",
    "Serene",
    "Shady",
    "Sharp",
    "Shimmering",
    "Shining",
    "Silent",
    "Silken",
    "Silly",
    "Silver",
    "Simple",
    "Sincere",
    "Skipping",
    "Sleepy",
    "Slight",
    "Slim",
    "Smart",
    "Smiling",
    "Smoky",
    "Smooth",
    "Snowy",
    "Soft",
    "Solar",
    "Solid",
    "Sonic",
    "Soothing",
    "Sound",
    "Southern",
    "Spacious",
    "Sparkling",
    "Speedy",
    "Spicy",
    "Spiral",
    "Spirited",
    "Spotted",
    "Spring",
    "Sprightly",
    "Spry",
    "Stalwart",
    "Starry",
    "Steady",
    "Steamy",
    "Stellar",
    "Still",
    "Stone",
    "Stormy",
    "Strange",
    "Strawberry",
    "Striking",
    "Strong",
    "Sunny",
    "Super",
    "Supersonic",
    "Sure",
    "Swirling",
    "Swift",
    "Sylvan",
    "Tall",
    "Tame",
    "Tangled",
    "Tangy",
    "Tender",
    "Thankful",
    "Thatch",
    "Thick",
    "Thoughtful",
    "Thriving",
    "Tidy",
    "Tiled",
    "Timber",
    "Tiny",
    "Toasty",
    "Tolerant",
    "Topaz",
    "Topsy",
    "Tough",
    "Tranquil",
    "Traveling",
    "Tremendous",
    "Tricky",
    "True",
    "Trusty",
    "Twilight",
    "Twinkling",
    "Ultimate",
    "Umber",
    "Unbound",
    "Understanding",
    "Unexpected",
    "Upbeat",
    "Uplifted",
    "Urban",
    "Valiant",
    "Velvet",
    "Verdant",
    "Vibrant",
    "Vintage",
    "Violet",
    "Vital",
    "Vivacious",
    "Vocal",
    "Voyaging",
    "Wandering",
    "Warm",
    "Watchful",
    "Watery",
    "Wavy",
    "Wealthy",
    "Weathered",
    "Wee",
    "Welcome",
    "Whispering",
    "White",
    "Whole",
    "Wild",
    "Willing",
    "Willow",
    "Windy",
    "Winding",
    "Winged",
    "Winner",
    "Winter",
    "Wise",
    "Witty",
    "Wondrous",
    "Wooden",
    "Woolly",
    "Working",
    "Woven",
    "Wry",
    "Yellow",
    "Yielding",
    "Young",
    "Zany",
    "Zealous",
    "Zesty",
    "Zigzag",
    "Zippy",
)
ALIAS_ANIMALS = (
    "Badger",
    "Beaver",
    "Bison",
    "Boar",
    "Camel",
    "Capybara",
    "Caribou",
    "Cat",
    "Cattle",
    "Chameleon",
    "Cheetah",
    "Chipmunk",
    "Cobra",
    "Cougar",
    "Coyote",
    "Crab",
    "Crane",
    "Cricket",
    "Crocodile",
    "Crow",
    "Cuckoo",
    "Deer",
    "Dingo",
    "Dog",
    "Dolphin",
    "Donkey",
    "Dove",
    "Duck",
    "Eagle",
    "Echidna",
    "Eel",
    "Egret",
    "Elephant",
    "Elk",
    "Emu",
    "Falcon",
    "Ferret",
    "Finch",
    "Firefly",
    "Flamingo",
    "Fly",
    "Fox",
    "Frog",
    "Gazelle",
    "Gecko",
    "Gerbil",
    "Gibbon",
    "Giraffe",
    "Gnat",
    "Goat",
    "Goldfinch",
    "Goose",
    "Gopher",
    "Gorilla",
    "Grasshopper",
    "Grebe",
    "Grouse",
    "Gull",
    "Hamster",
    "Hare",
    "Hawk",
    "Hedgehog",
    "Heron",
    "Herring",
    "Hippo",
    "Hornet",
    "Horse",
    "Hound",
    "Hummingbird",
    "Hyena",
    "Ibex",
    "Ibis",
    "Iguana",
    "Impala",
    "Jackal",
    "Jaguar",
    "Jay",
    "Jellyfish",
    "Kestrel",
    "Kingfisher",
    "Kiwi",
    "Koala",
    "Komodo",
    "Kookaburra",
    "Krill",
    "Ladybird",
    "Lamb",
    "Lark",
    "Lemur",
    "Leopard",
    "Lion",
    "Lizard",
    "Llama",
    "Lobster",
    "Locust",
    "Loon",
    "Lorikeet",
    "Lynx",
    "Macaw",
    "Magpie",
    "Mallard",
    "Manatee",
    "Mandrill",
    "Mantis",
    "Marmot",
    "Marten",
    "Meerkat",
    "Mink",
    "Minnow",
    "Mockingbird",
    "Mole",
    "Mongoose",
    "Monkey",
    "Moose",
    "Moth",
    "Mouse",
    "Mule",
    "Narwhal",
    "Newt",
    "Nightjar",
    "Ocelot",
    "Octopus",
    "Okapi",
    "Opossum",
    "Orangutan",
    "Orca",
    "Oriole",
    "Osprey",
    "Ostrich",
    "Otter",
    "Owl",
    "Oyster",
    "Panda",
    "Panther",
    "Parrot",
    "Partridge",
    "Peacock",
    "Pelican",
    "Penguin",
    "Perch",
    "Pheasant",
    "Pike",
    "Pigeon",
    "Piranha",
    "Platypus",
    "Plover",
    "Pony",
    "Porcupine",
    "Porpoise",
    "Puffin",
    "Puma",
    "Quail",
    "Quokka",
    "Rabbit",
    "Raccoon",
    "Rail",
    "Ram",
    "Rat",
    "Raven",
    "Reindeer",
    "Rhino",
    "Robin",
    "Rooster",
    "Salamander",
    "Salmon",
    "Sandpiper",
    "Sardine",
    "Scallop",
    "Scorpion",
    "Seahorse",
    "Seal",
    "Serval",
    "Shark",
    "Sheep",
    "Shrew",
    "Skunk",
    "Sloth",
    "Slug",
    "Snail",
    "Snake",
    "Sparrow",
    "Spider",
    "Squid",
    "Squirrel",
    "Stag",
    "Starfish",
    "Starling",
    "Stork",
    "Sturgeon",
    "Swallow",
    "Swan",
    "Swift",
    "Tapir",
    "Tarantula",
    "Termite",
    "Tern",
    "Thrush",
    "Tiger",
    "Toad",
    "Tortoise",
    "Toucan",
    "Trout",
    "Turkey",
    "Turtle",
    "Vulture",
    "Wallaby",
    "Walrus",
    "Wasp",
    "Weasel",
    "Whale",
    "Whippet",
    "Wombat",
    "Woodpecker",
    "Worm",
    "Wren",
    "Yak",
    "Zebra",
)


def alias_name(user_id: str, attempt: int = 0) -> str:
    """Stable two-word alias for a user id, e.g. Amber Otter."""
    seed = user_id if attempt == 0 else f"{user_id}:{attempt}"
    digest = hashlib.sha1(seed.encode()).digest()
    adjective = ALIAS_ADJECTIVES[int.from_bytes(digest[:4], "big") % len(ALIAS_ADJECTIVES)]
    animal = ALIAS_ANIMALS[int.from_bytes(digest[4:8], "big") % len(ALIAS_ANIMALS)]
    return f"{adjective} {animal}"


def display_names(users: list[User], viewer_id: str) -> dict[str, str]:
    """Owner keeps their name; everyone else gets a stable alias."""
    out: dict[str, str] = {}
    used: set[str] = set()
    for user in sorted(users, key=lambda u: u.id):
        if user.id == viewer_id:
            out[user.id] = user.name
            continue
        attempt = 0
        alias = alias_name(user.id)
        while alias in used:
            attempt += 1
            alias = alias_name(user.id, attempt)
        used.add(alias)
        out[user.id] = alias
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
        self.film_ids: dict[str, str] = json.loads(self.meta.get("film_ids", "{}"))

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


def _rank(
    scores: Mapping[str, float],
    names: dict[str, str],
    viewer_id: str,
    film: Mapping[str, float] | None = None,
) -> dict:
    """Top five, plus the viewer's row when they are further down."""
    ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
    rows = []
    for i, (uid, score) in enumerate(ranked):
        row = {"name": names.get(uid, "?"), "value": round(score), "you": uid == viewer_id, "rank": i + 1}
        if film is not None:
            row["film"] = round(film.get(uid, 0))
            row["tv"] = row["value"] - row["film"]
        rows.append(row)
    me = next((r for r in rows if r["you"]), None)
    return {
        "top": rows[:5],
        "me": me if me and me["rank"] > 5 else None,
        "rank": me["rank"] if me else 0,
        "total": len(rows),
    }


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

    per_user = defaultdict(float)
    per_user_film = defaultdict(float)
    for v in viewings:
        per_user[v.user_id] += v.seconds
        if v.item_type == "Movie":
            per_user_film[v.user_id] += v.seconds
    film_by_user = {uid: sec / 3600 for uid, sec in per_user_film.items()}
    hours = _rank({uid: sec / 3600 for uid, sec in per_user.items()}, names, viewer_id, film_by_user)
    people = sum(1 for seconds in per_user.values() if seconds > 0)
    genres = _genres(frame, mine, viewings, people)

    age = _age(frame, mine, period)
    return {
        "user": {"id": viewer_id, "name": owner},
        "period": period,
        "server": frame.meta.get("server_name", ""),
        "cards": {
            "hero": _hero(frame, mine, mine_h, total_h, tz),
            "server": _server_card(total_h, film_h, hours, people),
            "cast": _cast(frame, mine),
            "genres": genres,
            "shows": _my_shows(frame, mine),
            "films": _my_films(frame, mine),
            "all_films": _all_films(frame, viewings, names, viewer_id),
            "all_shows": _all_shows(frame, viewings, viewer_id),
            "sitting": _sitting(frame, viewings, viewer_id),
            "binge": _binge(frame, viewings, viewer_id),
            "clock": _clock(mine, viewings, tz),
            "streak": _streak(mine, tz),
            "twin": _twin(frame, mine, viewings, names, viewer_id),
            "bookends": _bookends(frame, mine),
            "age": age,
            "character": _character(age, viewer_id),
            "roundup": _roundup(frame, mine),
        },
    }


def _hero(frame: Frame, mine: list[Viewing], mine_h: float, total_h: float, tz: ZoneInfo) -> dict:
    months = [0.0] * 12
    for v in mine:
        months[v.first.astimezone(tz).month - 1] += v.seconds / 3600
    peak = max(range(12), key=lambda i: months[i]) if any(months) else None
    film_h = sum(v.seconds for v in mine if v.item_type == "Movie") / 3600
    return {
        "hours": round(mine_h, 1),
        "film_hours": round(film_h, 1),
        "tv_hours": round(mine_h, 1) - round(film_h, 1),
        "days": round(mine_h / 24, 1),
        "share": round(mine_h / total_h, 4) if total_h else 0,
        "months": [round(m, 1) for m in months],
        "peak_month": MONTHS_LONG[peak] if peak is not None else None,
        "peak_hours": round(months[peak], 1) if peak is not None else 0,
        "viewings": len(mine),
    }


def _server_card(total_h: float, film_h: float, hours: dict, people: int) -> dict:
    return {
        "hours": round(total_h),
        "film_hours": round(film_h),
        "tv_hours": round(total_h) - round(film_h),
        "people": people,
        "leaders": hours["top"],
        "me": hours["me"],
    }


def _cast(frame: Frame, mine: list[Viewing]) -> dict:
    actors: dict[str, dict[str, str]] = defaultdict(dict)
    directors: dict[str, set[str]] = defaultdict(set)
    for v in mine:
        item = frame.item(v.item_id)
        if not item:
            continue
        title = item.series_id or item.id
        label = (item.series_name or item.name) if item.series_id else item.name
        for name, kind, _person, _role in item.people:
            if kind == "Actor":
                actors[name].setdefault(title, label)
            elif kind == "Director":
                directors[name].add(title)
    ranked = sorted(actors.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    runner = sorted(directors.items(), key=lambda kv: (-len(kv[1]), kv[0]))[:1]
    return {
        "name": ranked[0][0] if ranked else None,
        "in": next(iter(ranked[0][1].values()), "") if ranked else "",
        "titles": len(ranked[0][1]) if ranked else 0,
        "runners": [{"name": n, "titles": len(t), "in": next(iter(t.values()), "")} for n, t in ranked[1:5]],
        "director": runner[0][0] if runner else None,
    }


def _genres(frame: Frame, mine: list[Viewing], all_viewings: list[Viewing], people: int) -> dict:
    def weights(viewings: list[Viewing]) -> dict[str, float]:
        weight: dict[str, float] = defaultdict(float)
        for v in viewings:
            item = frame.item(v.item_id)
            if not item or not item.genres:
                continue
            each = v.seconds / len(item.genres)
            for g in item.genres:
                weight[g] += each
        return weight

    mine_w = weights(mine)
    all_w = weights(all_viewings)
    # Both bars follow the viewer's order, so a segment sits in the same place
    # in each and the pair can be read straight down.
    names = [g for g, _w in sorted(mine_w.items(), key=lambda kv: -kv[1])[:6]]
    shown_mine = sum(mine_w.get(g, 0) for g in names) or 1
    shown_all = sum(all_w.get(g, 0) for g in names) or 1

    def rows(weight: dict[str, float], shown: float, divisor: int) -> list[dict]:
        total = sum(weight.values()) or 1
        return [
            {
                "name": g,
                "pct": round(100 * weight.get(g, 0) / total, 1),
                "width": round(100 * weight.get(g, 0) / shown, 1),
                "hours": round(weight.get(g, 0) / 3600 / divisor),
            }
            for g in names
        ]

    return {"mine": rows(mine_w, shown_mine, 1), "all": rows(all_w, shown_all, max(people, 1))}


def _series_map(frame: Frame, mine: list[Viewing]) -> tuple[dict[str, set[object]], dict[str, str | None]]:
    episodes: dict[str, set[object]] = defaultdict(set)
    series_ids: dict[str, str | None] = {}
    for v in mine:
        if v.item_type != "Episode":
            continue
        name, sid = frame.series_of(v.item_id, v.item_name)
        episodes[name].add(frame.episode_key(v.item_id, v.item_name) or v.item_id)
        if sid:
            series_ids[name] = sid
    return episodes, series_ids


def _my_shows(frame: Frame, mine: list[Viewing]) -> list[dict]:
    episodes, series_ids = _series_map(frame, mine)
    return [
        {"name": name, "episodes": len(keys), "series_id": series_ids.get(name)}
        for name, keys in sorted(episodes.items(), key=lambda kv: -len(kv[1]))[:5]
    ]


def _film_slot(frame: Frame, v: Viewing) -> tuple[Item | None, str, str, str]:
    """(item, key, poster id, name) for a film whose logged id may be retired."""
    item = frame.library_item(v.item_id, v.item_name)
    return (
        item,
        item.id if item else v.item_name.lower(),
        item.id if item else frame.film_ids.get(v.item_name.lower(), ""),
        item.name if item else v.item_name,
    )


def _my_films(frame: Frame, mine: list[Viewing]) -> dict:
    films: dict[str, dict] = {}
    for v in mine:
        if v.item_type != "Movie":
            continue
        # Two live films can share a title ("Mean Girls"); only an unknown id
        # falls back to the name, so a re-import still reunites.
        item, key, _pid, _name = _film_slot(frame, v)
        entry = films.setdefault(
            key,
            {"runtime": item.runtime if item else None, "best": 0.0},
        )
        entry["best"] = max(entry["best"], v.seconds)
    started = [f for f in films.values() if f["runtime"]]
    finished = sum(1 for f in started if f["best"] >= 0.85 * f["runtime"])
    episodes, series_ids = _series_map(frame, mine)
    top_shows = sorted(episodes.items(), key=lambda kv: (-len(kv[1]), kv[0]))[:5]
    return {
        "started": len(started),
        "finished": finished,
        "unfinished": len(started) - finished,
        "shows": len(episodes),
        "episodes": sum(len(keys) for keys in episodes.values()),
        "top_shows": [{"id": series_ids.get(name), "name": name, "episodes": len(keys)} for name, keys in top_shows],
    }


def _all_films(frame: Frame, viewings: list[Viewing], names: dict, viewer_id: str) -> list[dict]:
    films: dict[str, dict] = {}
    for v in viewings:
        if v.item_type != "Movie":
            continue
        _item, key, pid, name = _film_slot(frame, v)
        entry = films.setdefault(key, {"id": pid, "name": name, "people": set(), "you": False})
        entry["people"].add(v.user_id)
        entry["you"] = entry["you"] or v.user_id == viewer_id
    ranked = sorted(films.values(), key=lambda f: (-len(f["people"]), f["name"]))[:5]
    return [
        {
            "id": f["id"],
            "name": f["name"],
            "people": len(f["people"]),
            "you": f["you"],
        }
        for f in ranked
    ]


def _all_shows(frame: Frame, viewings: list[Viewing], viewer_id: str) -> list[dict]:
    episodes: dict[str, set[object]] = defaultdict(set)
    people: dict[str, set[str]] = defaultdict(set)
    series_ids: dict[str, str | None] = {}
    plays: dict[str, int] = defaultdict(int)
    mine: dict[str, set[object]] = defaultdict(set)
    for v in viewings:
        if v.item_type != "Episode":
            continue
        name, sid = frame.series_of(v.item_id, v.item_name)
        episodes[name].add(frame.episode_key(v.item_id, v.item_name) or v.item_id)
        people[name].add(v.user_id)
        plays[name] += 1
        if v.user_id == viewer_id:
            mine[name].add(frame.episode_key(v.item_id, v.item_name) or v.item_id)
        if sid:
            series_ids[name] = sid
    # People decide the order; the bar they see breaks a tie, so it always descends.
    ranked = sorted(people, key=lambda n: (-len(people[n]), -plays[n]))[:5]
    return [
        {
            "name": name,
            "people": len(people[name]),
            "episodes": len(episodes[name]),
            "plays": plays[name],
            "series_id": series_ids.get(name),
            "you_episodes": len(mine[name]),
        }
        for name in ranked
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
    best = {"episodes": 0, "series": None, "series_id": "", "day": None}
    for session in _sessions(viewings, viewer_id):
        run, previous, series = 0, None, None
        for v in session["items"]:
            if v.item_type != "Episode":
                run, previous = 0, None
                continue
            item = frame.item(v.item_id)
            key = ((item.season or 0), (item.episode or 0)) if item else None
            name = (item.series_name or v.item_name.split(" - ")[0]) if item else v.item_name.split(" - ")[0]
            if previous and name == series and key and key > previous:
                run += 1
            else:
                run, series = 1, name
            previous = key
            if run > best["episodes"]:
                sid = (item.series_id if item else None) or frame.series_by_name.get(frame.canonical(name)) or ""
                best = {"episodes": run, "series": series, "series_id": sid, "day": v.first.date().isoformat()}
    return best


def _streak(mine: list[Viewing], tz: ZoneInfo) -> dict:
    days = sorted({v.first.astimezone(tz).date() for v in mine})
    longest = run = 0
    previous = None
    for day in days:
        run = run + 1 if previous and (day - previous).days == 1 else 1
        longest = max(longest, run)
        previous = day
    return {
        "days": len(days),
        "longest": longest,
        "first": days[0].isoformat() if days else None,
        "last": days[-1].isoformat() if days else None,
        "watched": [day.isoformat() for day in days],
    }


def _twin(frame: Frame, mine: list[Viewing], viewings: list[Viewing], names: dict, viewer_id: str) -> dict | None:
    def titles(rows: list[Viewing]) -> dict[tuple[str, str], str]:
        out: dict[tuple[str, str], str] = {}
        for v in rows:
            if v.item_type == "Movie":
                _item, key, _pid, name = _film_slot(frame, v)
                out[("m", key)] = name
            elif v.item_type == "Episode":
                name, _sid = frame.series_of(v.item_id, v.item_name)
                out[("s", name.lower())] = name
        return out

    their = titles(mine)
    by_user: dict[str, list[Viewing]] = defaultdict(list)
    for v in viewings:
        by_user[v.user_id].append(v)
    best: tuple[tuple[int, float], str, set[tuple[str, str]]] | None = None
    for uid, rows in by_user.items():
        if uid == viewer_id:
            continue
        other = titles(rows)
        shared = set(their) & set(other)
        if not shared:
            continue
        # Shared titles first: a twin is someone who watched what you watched,
        # not someone with a small library that happens to overlap.
        score = (len(shared), len(shared) / len(set(their) | set(other)))
        if best is None or score > best[0]:
            best = (score, uid, shared)
    if best is None:
        return None
    _score, uid, shared = best
    examples = [their[key] for key in sorted(shared, key=lambda key: their[key])[:3]]
    return {"name": names.get(uid, "?"), "shared": len(shared), "of": len(their), "examples": examples}


def _bookends(frame: Frame, mine: list[Viewing]) -> dict:
    def row(v: Viewing) -> dict:
        if v.item_type == "Episode":
            name, sid = frame.series_of(v.item_id, v.item_name)
            return {"name": name, "id": sid or "", "at": v.first.date().isoformat(), "type": "episode"}
        _item, _key, pid, name = _film_slot(frame, v)
        return {"name": name, "id": pid, "at": v.first.date().isoformat(), "type": "film"}

    films = [v for v in mine if v.item_type != "Episode"]
    episodes = [v for v in mine if v.item_type == "Episode"]
    return {
        "film": row(min(films, key=lambda v: v.first)) if films else None,
        "show": row(min(episodes, key=lambda v: v.first)) if episodes else None,
    }


# A viewing age says how far back the median title sits, on a human scale:
# the newest thing you could watch is 16, 25 years older than that is 100.
AGE_SPAN = 25
# A viewing age gets a character from that era of television. The match is
# deliberately not based on what the viewer watched: the card is for fun.
AGE_CHARACTERS = {
    "The Spring Chicken": (
        ("Elle Woods", "Legally Blonde"),
        ("Ferris Bueller", "Ferris Bueller's Day Off"),
        ("Frodo Baggins", "The Lord of the Rings"),
    ),
    "The Young Gun": (
        ("Marty McFly", "Back to the Future"),
        ("Leslie Knope", "Parks and Recreation"),
        ("Peter Parker", "Spider-Man"),
    ),
    "The Modern Viewer": (
        ("Michael Scott", "The Office"),
        ("Carrie Bradshaw", "Sex and the City"),
        ("Tony Soprano", "The Sopranos"),
    ),
    "The Noughties Kid": (
        ("Ron Burgundy", "Anchorman"),
        ("Miranda Priestly", "The Devil Wears Prada"),
        ("Sherlock Holmes", "Sherlock"),
    ),
    "The Retro Viewer": (
        ("Walter White", "Breaking Bad"),
        ("Don Draper", "Mad Men"),
        ("Rose DeWitt Bukater", "Titanic"),
    ),
    "The Old Timer": (
        ("Carl Fredricksen", "Up"),
        ("Logan Roy", "Succession"),
        ("Violet Crawley", "Downton Abbey"),
    ),
}


def _character(age: dict | None, viewer_id: str) -> dict | None:
    """A character for the age band, varied by viewer so neighbours differ."""
    if not age:
        return None
    faces = AGE_CHARACTERS[age["label"]]
    name, show = faces[sum(viewer_id.encode()) % len(faces)]
    return {"name": name, "show": show}


AGE_BANDS = [
    (22, "The Spring Chicken"),
    (35, "The Young Gun"),
    (50, "The Modern Viewer"),
    (65, "The Noughties Kid"),
    (80, "The Retro Viewer"),
    (999, "The Old Timer"),
]


def _age(frame: Frame, mine: list[Viewing], period: str) -> dict | None:
    weight: dict[int, float] = defaultdict(float)
    for v in mine:
        # The log can hold a retired id: a film the library still has under a
        # new one. Resolving it keeps the re-imported share of the mean.
        item = frame.library_item(v.item_id, v.item_name)
        if item and item.year:
            weight[item.year] += v.seconds
    if not weight:
        return None
    # A mean, not a median: the median clusters every current viewer on last
    # year, which makes the whole server look the same age.
    total = sum(weight.values())
    average = round(sum(year * seconds for year, seconds in weight.items()) / total)
    reference = int(period) if period.isdigit() else datetime.now(UTC).year
    age = min(max(round(16 + (reference - average) * 84 / AGE_SPAN), 16), 100)
    label = next(name for limit, name in AGE_BANDS if age < limit)
    return {
        "year": average,
        "age": age,
        "label": label,
        "oldest": min(weight),
        "newest": max(weight),
    }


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


def _roundup(frame: Frame, mine: list[Viewing]) -> dict:
    films: set[str] = set()
    shows: set[str] = set()
    episodes: set[object] = set()
    for v in mine:
        if v.item_type == "Movie":
            item = frame.library_item(v.item_id, v.item_name)
            if item and item.runtime:
                films.add(item.id)
        elif v.item_type == "Episode":
            shows.add(frame.series_of(v.item_id, v.item_name)[0])
            episodes.add(frame.episode_key(v.item_id, v.item_name) or v.item_id)
    hours = _hours(mine)
    return {
        "hours": round(hours),
        "days": round(hours / 24, 1),
        "films": len(films),
        "shows": len(shows),
        "episodes": len(episodes),
    }
