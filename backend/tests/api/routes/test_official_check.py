from datetime import date
from urllib.error import URLError

from app.analytics.history import DrawRecord
from app.core.config import settings

URL = f"{settings.API_V1_STR}/analytics/history/official-check/lotofacil"


def test_requires_admin(client, normal_user_token_headers):
    assert client.post(URL, headers=normal_user_token_headers).status_code == 403


def test_missing_is_read_only(client, superuser_token_headers, db, monkeypatch):
    from app.analytics import caixa
    from app.models import LotteryDraw
    contest = 2147483647
    monkeypatch.setattr(caixa, "fetch", lambda modality, number: DrawRecord(
        modality, contest, date(2026, 1, 1), tuple(range(1, 16)),
        caixa.endpoint(modality, contest), "a" * 64))
    response = client.post(URL, headers=superuser_token_headers, params={"contest": contest})
    assert response.status_code == 200
    assert response.json()["missing"] == [{"modality": "lotofacil", "contest": contest}]
    assert not response.json()["officially_verified"]
    assert db.get(LotteryDraw, ("lotofacil", contest)) is None


def test_source_unavailable(client, superuser_token_headers, monkeypatch):
    from app.analytics import caixa
    def unavailable(*args):
        raise URLError("offline")
    monkeypatch.setattr(caixa, "fetch", unavailable)
    assert client.post(URL, headers=superuser_token_headers).status_code == 503


def test_third_party_is_never_official(client, superuser_token_headers, db, monkeypatch):
    from app.analytics import third_party
    from app.models import LotteryDraw
    contest = 2147483646
    record = DrawRecord("lotofacil", contest, date(2026, 1, 1), tuple(range(1, 16)),
                        third_party.endpoint("lotofacil", contest), "b" * 64)
    monkeypatch.setattr(third_party, "fetch", lambda modality, number: record)
    response = client.post(URL, headers=superuser_token_headers,
                           params={"contest": contest, "provider": "third_party"})
    assert response.status_code == 200
    assert response.json()["provider"] == "third_party"
    assert not response.json()["officially_verified"]
    assert db.get(LotteryDraw, ("lotofacil", contest)) is None
