"""TMDB person portraits. Called only by the image route, and only when it has a key."""

from __future__ import annotations

import httpx

API = "https://api.themoviedb.org/3"
IMAGE = "https://image.tmdb.org/t/p/w500"


class Tmdb:
    def __init__(self, key: str) -> None:
        self.key = key

    def portrait(self, name: str) -> bytes | None:
        with httpx.Client(timeout=20, headers={"Authorization": f"Bearer {self.key}"}) as client:
            found = client.get(f"{API}/search/person", params={"query": name})
            results = found.json().get("results") or []
            path = results[0].get("profile_path") if results else None
            if not path:
                return None
            image = client.get(IMAGE + path)
            return image.content if image.status_code == 200 else None
