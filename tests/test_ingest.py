from datetime import UTC, datetime
from pathlib import Path

from unjelled.ingest import ingest
from unjelled.model import Play, User
from unjelled.settings import Settings
from unjelled.store import Store


class FakeJellyfin:
    def users(self):
        return [User("u1", "alex")]

    def playback(self):
        return [Play(datetime(2026, 1, 1, tzinfo=UTC), "u1", "i1", "Movie", "Film", "Kodi", "TV", 600, 3600)]

    def items(self, ids):
        return {}

    def episode_total(self, series_id):
        return 0

    def server_name(self):
        return "fake"


def test_ingest_leaves_the_rows_in_the_renamed_file(tmp_path):
    settings = Settings("http://x", "k", None, tmp_path, "Europe/London")
    ingest(settings, jellyfin=FakeJellyfin())

    reopened = Store(Path(settings.db_path))
    assert len(reopened.plays()) == 1
    assert [u.name for u in reopened.users()] == ["alex"]
    assert not Path(str(settings.db_path) + "-wal").exists()
