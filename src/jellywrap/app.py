"""HTTP surface. JSON for the cards, cached images, and the page itself."""

from __future__ import annotations

import hashlib
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .jellyfin import Jellyfin
from .model import User
from .settings import Settings, can_see_others
from .stats import wrapped
from .store import Store
from .tmdb import Tmdb

WEB = Path(__file__).parent / "web"


def default_user_name(users: list[User], can_see_others: tuple[str, ...]) -> str:
    by_name = {u.name.lower(): u.name for u in users}
    for user in can_see_others:
        if user.lower() in by_name:
            return by_name[user.lower()]

    return users[0].name if users else ""


def create_app(settings: Settings | None = None) -> FastAPI:
    app = FastAPI(title="jellywrap")

    def configure() -> Settings:
        return settings or Settings.from_env()

    def store() -> Store:
        cfg = configure()
        if not cfg.db_path.exists():
            raise HTTPException(503, "no cache yet — run `jellywrap ingest`")
        return Store(cfg.db_path)

    @app.get("/api/health")
    def health() -> dict:
        cfg = configure()
        return {
            "ok": True,
            "cache": cfg.db_path.exists(),
            "configured": {"jellyfin": True, "tmdb": bool(cfg.tmdb_key)},
        }

    @app.get("/api/meta")
    def meta() -> dict:
        cfg = configure()
        st = store()
        users = st.users()
        plays = st.plays()
        years = sorted({p.at.year for p in plays}, reverse=True)
        return {
            "server": st.meta().get("server_name", ""),
            "ingested_at": st.meta().get("ingested_at", ""),
            "years": years,
            "default_user": default_user_name(users, cfg.can_see_others),
            "users": [{"id": u.id, "name": u.name} for u in users],
            "can_see_others": list(cfg.can_see_others),
            "configured": {"jellyfin": True, "tmdb": bool(cfg.tmdb_key)},
        }

    @app.get("/api/wrapped")
    def api_wrapped(user: str | None = None, period: str | None = None) -> JSONResponse:
        cfg = configure()
        st = store()
        all_users = st.users()
        users = {u.name.lower(): u for u in all_users}
        chosen = users.get((user or default_user_name(all_users, cfg.can_see_others)).lower())
        if not chosen:
            raise HTTPException(404, f"unknown user {user}")

        show_others = can_see_others(chosen.name, cfg.can_see_others)
        year = period or str(max((p.at.year for p in st.plays()), default=2025))
        try:
            payload = wrapped(st, chosen.id, year, cfg.tz, show_others=show_others)
        except Exception as exc:  # surface a readable error instead of a stack trace in the page
            raise HTTPException(400, str(exc)) from exc
        return JSONResponse(payload)

    @app.get("/img/{item_id}.jpg")
    def image(item_id: str, kind: str = "Primary") -> FileResponse:
        cfg = configure()
        cached = cfg.image_dir / f"{item_id}-{kind}.jpg"
        if cached.exists():
            return FileResponse(cached)
        jf = Jellyfin(cfg.jellyfin_url, cfg.jellyfin_key)
        blob = jf.image(item_id, kind)
        if not blob:
            raise HTTPException(404, "no image")
        cfg.image_dir.mkdir(parents=True, exist_ok=True)
        cached.write_bytes(blob)
        return FileResponse(cached)

    @app.get("/face.jpg")
    def face(name: str) -> FileResponse:
        cfg = configure()
        cached = cfg.image_dir / f"face-{hashlib.sha1(name.lower().encode()).hexdigest()[:16]}.jpg"
        if cached.exists():
            return FileResponse(cached)
        blob = Tmdb(cfg.tmdb_key).portrait(name) if cfg.tmdb_key else None
        if not blob:
            raise HTTPException(404, "no portrait")
        cfg.image_dir.mkdir(parents=True, exist_ok=True)
        cached.write_bytes(blob)
        return FileResponse(cached)

    if WEB.exists():
        app.mount("/", StaticFiles(directory=WEB, html=True), name="web")

    return app


app = create_app()
