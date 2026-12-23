from jellywrap.app import default_user_name
from jellywrap.model import User
from jellywrap.settings import Settings, can_see_others


def test_can_see_others_from_env(monkeypatch):
    monkeypatch.setenv("JELLYWRAP_JELLYFIN_URL", "http://x")
    monkeypatch.setenv("JELLYWRAP_JELLYFIN_KEY", "k")
    monkeypatch.setenv("JELLYWRAP_CAN_SEE_OTHERS", "alex, sam")
    assert Settings.from_env().can_see_others == ("alex", "sam")


def test_can_see_others_default_to_no_one(monkeypatch):
    monkeypatch.setenv("JELLYWRAP_JELLYFIN_URL", "http://x")
    monkeypatch.setenv("JELLYWRAP_JELLYFIN_KEY", "k")
    monkeypatch.delenv("JELLYWRAP_CAN_SEE_OTHERS", raising=False)
    assert Settings.from_env().can_see_others == ()


def test_can_see_others_matches_names_and_star():
    assert can_see_others("alex", ("alex", "sam"))
    assert can_see_others("alex", ("*",))
    assert not can_see_others("alex", ("sam",))
    assert not can_see_others("alex", ())


def test_default_user_prefers_configured_user_then_first():
    users = [User("1", "Sam"), User("2", "Alex")]
    assert default_user_name(users, ("alex", "sam")) == "Alex"
    assert default_user_name(users, ("*",)) == "Sam"
    assert default_user_name(users, ()) == "Sam"
