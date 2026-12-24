# Jellywrap

Jellywrap makes a Jellyfin Wrapped for your server: 16 recap cards for one
person's year of watching. You run it on your own machine, export the cards, and
share the images with that person. They never need to open the app.

It reads the Playback Reporting plugin through a Jellyfin admin API key, corrects
the watch times, and compares the selected person with everyone else on the
server. Other accounts get stable aliased names.

![Two synthetic Jellywrap cards for a demo viewer](docs/demo.png)

## Run

```bash
cp .env.example .env    # set JELLYWRAP_JELLYFIN_URL and JELLYWRAP_JELLYFIN_KEY
uv sync
uv run jellywrap ingest
uv run jellywrap serve  # http://127.0.0.1:8000
```

`ingest` reads the playback history over the admin API and builds
`data/cache.db`. `serve` starts the app on localhost. There is no login, so only
the server owner should run it.

Pick a user and a period, then click **Export pack** to download a zip of 16
PNGs at 2160×2700. Send the zip to the person whose cards they are.

Other users are always included in the server stats under stable aliased names,
for example `Amber Otter`. By default the picker lists only the selected user. Set
`JELLYWRAP_CAN_SEE_OTHERS` to `*`, or list the usernames you want to let pick
other users, to show everyone in the picker. The app has no login, so keep it
local and share only the exported images.

## Configuration

Set these in `.env` or the environment. Never commit `.env` or print its keys.

| Variable | Required | Default | Purpose |
| --- | --- | --- | --- |
| `JELLYWRAP_JELLYFIN_URL` | yes | | Jellyfin server URL |
| `JELLYWRAP_JELLYFIN_KEY` | yes | | Admin API key |
| `JELLYWRAP_CAN_SEE_OTHERS` | no | none | Comma separated usernames who can see other users, or `*` for everyone |
| `JELLYWRAP_TMDB_KEY` | no | | Actor portraits for the cast card |
| `JELLYWRAP_TZ` | no | `Europe/London` | Timezone for local dates and hours |
| `JELLYWRAP_DATA_DIR` | no | `data` | Cache and image directory |

Keys stay on the server and are never sent to the browser.

## Why the numbers differ from Jellyfin

The plugin records wall-clock time, so a paused client keeps counting and a
rewind writes another row for the same episode. That makes the raw totals about a
third too high.

Jellywrap corrects for this before counting:

- A viewing is capped once at the item runtime × 1.02.
- Rewind fragments merge into one viewing.
- Rows for the same user and item less than 30 days apart count as one viewing.
- Films, episodes, and people are counted as distinct items.
- Shows rank by episode count, not by hours.

A card that counts repeat plays says so.

## Development

```bash
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
uv run ty check .
```

- `src/jellywrap/viewings.py`: the viewing rule, the only place durations are decided
- `src/jellywrap/stats.py`: every card's numbers as pure functions
- `src/jellywrap/jellyfin.py`, `store.py`, `ingest.py`: API client, SQLite cache, rebuild
- `src/jellywrap/tmdb.py`: actor portraits, because Jellyfin's person image endpoints return 404 on this server
- `src/jellywrap/web/`: card layout, export, and vendored libraries
