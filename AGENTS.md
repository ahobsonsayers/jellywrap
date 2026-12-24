# jellywrap

A Jellyfin wrapped: one year of one person's watching, as 16 shareable cards plus a PNG/ZIP export. Runs on localhost only, no auth.

## Run

```bash
set -a && . ./.env && set +a          # Jellyfin URL/key, TMDB key, TZ, DATA_DIR, CAN_SEE_OTHERS
uv sync
uv run jellywrap ingest              # rebuilds data/cache.db over the admin API
uv run jellywrap serve --port 8899   # port 8000 is free; 8765 is another service
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
uv run ty check .
```

`?user=<name>&period=YYYY&only=N` on the page renders one user, one year, one card — that is how cards are screenshotted.

## Layout

- `src/jellywrap/viewings.py` — the viewing rule. Duration decisions live only here.
- `src/jellywrap/stats.py` — every number on every card, as pure functions.
- `src/jellywrap/jellyfin.py`, `store.py`, `ingest.py` — API client, SQLite cache, rebuild.
- `src/jellywrap/app.py`, `settings.py`, `cli.py` — HTTP API, environment config, CLI.
- `src/jellywrap/model.py` — typed records for plays, items, users and viewings.
- `src/jellywrap/tmdb.py` — actor portraits only (Jellyfin's person-image endpoints 404 on this server).
- `src/jellywrap/web/` — `app.js` builds all cards, `cards.css` styles them, `vendor/` holds `html-to-image` and `jszip`.
- `tests/` — pytest coverage for ingest, settings, stats and viewings.
- `docs/demo.png` — synthetic README preview. Use fake names, titles and stats only.

## Rules that keep the numbers honest

- Play durations are wall-clock, so they overstate media time by about a third. A viewing is capped once at `runtime × 1.02`.
- Rows of the same (user, item) less than 30 days apart are one viewing.
- Episodes are identified by (series id, season, number), never `ItemId`: a re-imported file gets a new id. A show name shared by two series resolves by episode title, fed by ingest's `shared_series` meta.
- Films key on the live library id, falling back to the lowercased title for retired ids. `film_ids` recovers posters for those.
- Counts are uniques: distinct films, distinct episodes, distinct people. Only card 12's second bar counts plays, and it says so.
- Rank shows by episode count, never by time. Hours belong to the whole year of TV, not to one series.
- Films are counted as films, or by total hours across all films. Ranking one film against another by time is allowed.
- Other users appear as stable two-word aliases generated from their user id, for example `Amber Otter`. The selected user is "You" in accent colour.
- `JELLYWRAP_CAN_SEE_OTHERS` lists the usernames who can pick other users in the picker. `*` means everyone, empty means no one. Server stats always include other users under aliased names. Default picker user is the first listed user present, else the first cached user.
- The personality on card 15 comes from the viewing age band, not from what the viewer watched. Three characters per band, picked by a stable hash of the user id.
- Every card sentence is computed from stats. No hand-written claims about a person.

## Frontend notes

- Cards are 1080×1350, rendered scaled to 720 wide. Export is 2x at 2160×2700.
- Card CSS is scoped with `[data-card="<name>"]`, not a class: `frame()` sets `data-card`, never a matching class.
- Gradient text needs `padding-bottom` or descenders (j, g, y) are clipped.
- `TOTAL = 16` in `app.js` drives the `NN / 16` stamp; adding a card means bumping it and the indices in the `render()` array.
- The picker uses `meta.can_see_others` to decide whether to list all users or only the selected one. The selected user follows `?user=` when present, else `meta.default_user`.
- There is no login. `JELLYWRAP_CAN_SEE_OTHERS` is a picker visibility rule, not authentication.

## CI

- CI calls reusable workflows from `ahobsonsayers/github-workflows`. PR runs lint and test. Main pushes `develop` and the commit sha to GHCR. Release promotes the sha image to `latest` and the release tag.

## Config

Environment only, loaded from `.env` (gitignored, mode 600): `JELLYWRAP_JELLYFIN_URL`, `JELLYWRAP_JELLYFIN_KEY`, `JELLYWRAP_TMDB_KEY`, `JELLYWRAP_TZ`, `JELLYWRAP_DATA_DIR`, `JELLYWRAP_CAN_SEE_OTHERS`. Never print, log or copy a key value, and never send one to the browser. Never commit `.env`, `data/`, real names, real viewing stats, or real poster and actor images.
