"""Cloud import authorization and validation (no persistent writes)."""
from fastapi.testclient import TestClient

from app.core.config import settings

URL = f"{settings.API_V1_STR}/analytics/history/import"
PAYLOAD = {
    "csv": "modalidade,concurso,data,dezenas\nlotofacil,1,2003-09-29,1 2 3 4 5 6 7 8 9 10 11 12 13 14 15\n",
    "source_url": "https://example.com/test-fixture",
}


def test_import_requires_authentication(client: TestClient):
    assert client.post(URL, json=PAYLOAD).status_code in (401, 403)


def test_import_requires_admin(client: TestClient, normal_user_token_headers):
    assert client.post(URL, json=PAYLOAD, headers=normal_user_token_headers).status_code == 403


def test_import_dry_run(client: TestClient, superuser_token_headers):
    result = client.post(URL, json=PAYLOAD, headers=superuser_token_headers)
    assert result.status_code == 200
    assert result.json() == {"validated": 1, "inserted": 0, "dry_run": True}


def test_invalid_csv(client: TestClient, superuser_token_headers):
    result = client.post(URL, json={**PAYLOAD, "csv": "invalid"}, headers=superuser_token_headers)
    assert result.status_code == 422


def test_import_apply_is_idempotent(client: TestClient, superuser_token_headers, db):
    from app.models import LotteryDraw

    key = ("lotofacil", 1)
    assert db.get(LotteryDraw, key) is None, "Requires disposable DB"
    try:
        payload = {**PAYLOAD, "apply": True}
        first = client.post(URL, json=payload, headers=superuser_token_headers)
        assert first.status_code == 200
        assert first.json()["inserted"] == 1
        second = client.post(URL, json=payload, headers=superuser_token_headers)
        assert second.status_code == 200
        assert second.json()["inserted"] == 0
        history = client.get(f"{settings.API_V1_STR}/analytics/history/lotofacil").json()
        assert history["count"] == 1
    finally:
        row = db.get(LotteryDraw, key)
        if row is not None:
            db.delete(row)
            db.commit()
