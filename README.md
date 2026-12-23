# jellywrap

Turns one year of a Jellyfin server's playback history into 16 cards for one
viewer. Other accounts appear masked, and the app only reads from Jellyfin.

It needs a Jellyfin admin API key and the Playback Reporting plugin. Run it for
server admins only: it has no login. By default a user sees only their own stats
and picker entry. Set `JELLYWRAP_CAN_SEE_OTHERS` to let listed usernames see
other users, or `*` for everyone.

![Two synthetic jellywrap cards for a demo viewer](docs/demo.png)

## Run

```bash
cp .env.example .env    # set JELLYWRAP_JELLYFIN_URL and JELLYWRAP_JELLYFIN_KEY
uv sync
uv run jellywrap ingest
uv run jellywrap serve  # http://127.0.0.1:8000
```

`ingest` reads the playback history over the admin API and builds
`data/cache.db`. `serve` binds to localhost with no authentication.

Pick a user and a period, then **Export pack** to download a zip of 16 PNGs at
2160×2700.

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

The plugin records wall-clock time. A paused client keeps counting, and a rewind
writes another row for the same episode, so raw totals are about a third too
high.

jellywrap corrects for this before counting:

- A viewing is capped once at the item runtime × 1.02.
- Rewind fragments merge into one viewing.
- Rows for the same user and item less than 30 days apart count as one viewing.
- Films, episodes, and people are counted as distinct items.
- Shows rank by episode count, not by hours.

A card that counts repeat plays says so.

## Development

```bash
uv run pytest -q
uv run ruff check src tests
```

- `src/jellywrap/viewings.py`: the viewing rule, the only place durations are decided
- `src/jellywrap/stats.py`: every card's numbers as pure functions
- `src/jellywrap/jellyfin.py`, `store.py`, `ingest.py`: API client, SQLite cache, rebuild
- `src/jellywrap/tmdb.py`: actor portraits, because Jellyfin's person image endpoints return 404 on this server
- `src/jellywrap/web/`: card layout, export, and vendored libraries
