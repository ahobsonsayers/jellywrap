# jellywrap

A Jellyfin wrapped: one year of watching, as sixteen shareable cards.

Reads the Playback Reporting plugin's table over the admin API, repairs the
numbers (wall-clock durations capped at runtime, rewind fragments merged,
repeat plays inside 30 days counted as one viewing), and renders a pack about
one person against everyone else — with every other account anonymised.

## Run it

```bash
cp .env.example .env    # fill in your Jellyfin URL and an admin API key
uv sync
uv run jellywrap ingest
uv run jellywrap serve   # http://127.0.0.1:8000
```

Pick a user and a year, then **Export pack** for a zip of PNGs at 2160×2700.

## Why the numbers differ from your server's dashboard

The plugin records wall-clock time: a paused client keeps counting, a rewind
writes a second row for the same episode. Raw totals are about a third too high.
Each viewing is capped once at the item's own runtime, so a 42-minute episode
can never contribute 21 hours.

## Layout

- `src/jellywrap/viewings.py` — the viewing rule, the only place durations are decided
- `src/jellywrap/stats.py` — every card's numbers, pure functions
- `src/jellywrap/jellyfin.py` — the API client
- `src/jellywrap/web/` — the page, the cards, the export

Config is environment only. The app stores no secrets.
