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


XLSX_URL = f"{settings.API_V1_STR}/analytics/history/convert-xlsx"
XLSX_QUERY = {"modality": "lotofacil", "source_url": PAYLOAD["source_url"]}


def test_xlsx_requires_admin(client, normal_user_token_headers):
    assert client.post(XLSX_URL, params=XLSX_QUERY, content=b"invalid",
                       headers={**normal_user_token_headers, "Content-Type": "application/octet-stream"}).status_code == 403


def test_xlsx_conversion_read_only(client, superuser_token_headers, db):
    import io
    from openpyxl import Workbook
    from app.models import LotteryDraw

    assert db.get(LotteryDraw, ("lotofacil", 1)) is None
    book = Workbook()
    sheet = book.active
    sheet.append(["Concurso", "Data Sorteio", *[f"Bola{i}" for i in range(1, 16)]])
    sheet.append([1, "29/09/2003", *range(1, 16)])
    buffer = io.BytesIO()
    book.save(buffer)
    book.close()
    headers = {**superuser_token_headers, "Content-Type": "application/octet-stream"}
    result = client.post(XLSX_URL, params=XLSX_QUERY, content=buffer.getvalue(), headers=headers)
    assert result.status_code == 200
    assert result.json()["dry_run"] is True
    assert result.json()["csv"].splitlines() == PAYLOAD["csv"].splitlines()
    assert db.get(LotteryDraw, ("lotofacil", 1)) is None
    assert client.post(XLSX_URL, params=XLSX_QUERY, content=b"invalid", headers=headers).status_code == 422
    assert client.post(XLSX_URL, params=XLSX_QUERY, content=b"x" * 5_000_001, headers=headers).status_code == 413


def test_manual_lotofacil_trial(client, superuser_token_headers, normal_user_token_headers, db, monkeypatch):
    from datetime import date, timedelta

    from sqlmodel import delete, select

    from app.models import LotteryDraw

    endpoint = f"{settings.API_V1_STR}/analytics/research/lotofacil/trial"
    monkeypatch.setattr(settings, "NEX_BETA_RESEARCH_ENABLED", True)
    monkeypatch.setattr(settings, "NEX_BETA_GENERATOR_ENABLED", True)
    assert client.get(endpoint).status_code in (401, 403)
    assert db.exec(select(LotteryDraw).where(LotteryDraw.modality == "lotofacil")).first() is None
    assert client.get(endpoint, headers=normal_user_token_headers).status_code == 422
    start = date(2004, 1, 1)
    lines = ["modalidade,concurso,data,dezenas"]
    for i in range(1, 102):
        numbers = " ".join(str((j+i) % 25 + 1) for j in range(15))
        lines.append(f"lotofacil,{i},{start + timedelta(days=i)},{numbers}")
    try:
        for count in (100, 101):
            payload = {**PAYLOAD, "csv": "\n".join(lines[:count+1]), "apply": True}
            result = client.post(URL, headers=superuser_token_headers, json=payload)
            assert result.status_code == 200, result.text
            assert result.json()["inserted"] == (100 if count == 100 else 1)
            response = client.get(endpoint, headers=normal_user_token_headers)
            assert response.status_code == 200, response.text
            data = response.json()
            assert data == client.get(endpoint, headers=normal_user_token_headers).json()
            assert data["last"] == count and len(data["draws"]) == 100
            assert str(count-100) not in data["draws"]
            assert len({tuple(g) for g in data["games"]}) == 4
            for game in data["games"]:
                assert len(game) == len(set(game)) == 15 and 1 <= min(game) <= max(game) <= 25
            for method in ("frequency", "uniform"):
                assert len(data[method]) == 5 and 0 <= sum(data[method]) <= 200
        monkeypatch.setattr(settings, "NEX_BETA_RESEARCH_ENABLED", False)
        assert client.get(endpoint, headers=normal_user_token_headers).status_code == 503
    finally:
        db.exec(delete(LotteryDraw).where(
            LotteryDraw.modality == "lotofacil",
            LotteryDraw.source_url == PAYLOAD["source_url"],
            LotteryDraw.contest <= 101,
        ))
        db.commit()
