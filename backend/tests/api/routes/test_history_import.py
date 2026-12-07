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
    assert result.json() == {"validated": 1, "matched": 0, "missing": 1, "inserted": 0, "dry_run": True}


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
        assert first.json() == {"validated": 1, "matched": 0, "missing": 1, "inserted": 1, "dry_run": False}
        second = client.post(URL, json=payload, headers=superuser_token_headers)
        assert second.status_code == 200
        assert second.json() == {"validated": 1, "matched": 1, "missing": 0, "inserted": 0, "dry_run": False}
        history = client.get(f"{settings.API_V1_STR}/analytics/history/lotofacil").json()
        assert history["count"] == 1
    finally:
        row = db.get(LotteryDraw, key)
        if row is not None:
            db.delete(row)
            db.commit()


def test_preview_checks_stored_conflicts_without_writing(
    client: TestClient, superuser_token_headers, db
):
    from app.models import LotteryDraw

    key = ("lotofacil", 1)
    missing_key = ("lotofacil", 2)
    assert db.get(LotteryDraw, key) is None, "Requires disposable DB"
    assert db.get(LotteryDraw, missing_key) is None, "Requires disposable DB"
    try:
        first = client.post(URL, json={**PAYLOAD, "apply": True}, headers=superuser_token_headers)
        assert first.status_code == 200
        original = db.get(LotteryDraw, key)
        original_hash = original.source_sha256
        original_numbers = list(original.numbers)
        original_date = original.drawn_on
        header, row = PAYLOAD["csv"].splitlines()
        new_row = row.replace(",1,2003-09-29,", ",2,2003-10-06,")
        matching = {**PAYLOAD, "csv": f"{header}\n{new_row}\n{row}\n",
                    "source_url": "https://example.com/other-reference"}
        preview = client.post(URL, json=matching, headers=superuser_token_headers)
        assert preview.status_code == 200
        assert preview.json() == {"validated": 2, "matched": 1, "missing": 1, "inserted": 0, "dry_run": True}
        assert db.get(LotteryDraw, missing_key) is None

        for conflicting_row in (
            row.replace("14 15", "14 16"),
            row.replace("2003-09-29", "2003-09-30"),
        ):
            conflict = {**matching, "csv": f"{header}\n{new_row}\n{conflicting_row}\n"}
            for apply in (False, True):
                rejected = client.post(URL, json={**conflict, "apply": apply},
                                       headers=superuser_token_headers)
                assert rejected.status_code == 422
                assert "Conflito no concurso lotofacil/1" in rejected.json()["detail"]
                assert db.get(LotteryDraw, missing_key) is None
        db.expire_all()
        stored = db.get(LotteryDraw, key)
        assert stored.source_sha256 == original_hash
        assert stored.numbers == original_numbers
        assert stored.drawn_on == original_date
        assert stored.source_url == PAYLOAD["source_url"]
    finally:
        db.rollback()
        for cleanup_key in (key, missing_key):
            existing = db.get(LotteryDraw, cleanup_key)
            if existing is not None:
                db.delete(existing)
        db.commit()


def test_preview_mixed_modalities_is_read_only(client: TestClient, superuser_token_headers, db):
    from app.models import LotteryDraw

    keys = [("lotofacil", 2), ("megasena", 2)]
    assert all(db.get(LotteryDraw, key) is None for key in keys)
    csv = PAYLOAD["csv"].splitlines()[0] + "\n"
    csv += "lotofacil,2,2003-10-06,1 2 3 4 5 6 7 8 9 10 11 12 13 14 15\n"
    csv += "megasena,2,1996-03-18,1 2 3 4 5 6\n"
    result = client.post(URL, json={**PAYLOAD, "csv": csv}, headers=superuser_token_headers)
    assert result.status_code == 200
    assert result.json() == {"validated": 2, "matched": 0, "missing": 2, "inserted": 0, "dry_run": True}
    assert all(db.get(LotteryDraw, key) is None for key in keys)
