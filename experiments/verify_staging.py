"""Verify real staging permissions and API on an empty disposable staging DB."""
import os
from urllib.parse import urlsplit

import psycopg
from fastapi.testclient import TestClient

from app.main import app
from app.api.deps import get_db

def denied(conn, statement):
    try:
        with conn.transaction():
            conn.execute(statement)
    except psycopg.errors.InsufficientPrivilege:
        return
    raise AssertionError("Permission unexpectedly granted")


def main():
    app_dsn = os.environ["DATABASE_URL"]
    sync_dsn = os.environ["NEX_SYNC_DATABASE_URL"]
    for dsn, name in ((app_dsn, "nex_app"), (sync_dsn, "nex_sync")):
        url = urlsplit(dsn)
        if url.hostname != "127.0.0.1" or url.path != "/nex_staging" or url.username != name:
            raise ValueError("Use only the disposable local staging configuration")
    with psycopg.connect(app_dsn) as conn:
        assert conn.execute("SELECT current_user").fetchone()[0] == "nex_app"
        conn.execute("SELECT count(*) FROM lottery_draw")
        denied(conn, "DELETE FROM lottery_draw WHERE false")
        denied(conn, "UPDATE lottery_sync_status SET state=state WHERE false")
    with psycopg.connect(sync_dsn) as conn:
        assert conn.execute("SELECT current_user").fetchone()[0] == "nex_sync"
        conn.execute("SELECT count(*) FROM lottery_draw")
        conn.execute("UPDATE lottery_sync_status SET state=state WHERE false")
        denied(conn, 'SELECT * FROM "user" LIMIT 0')
        denied(conn, "DELETE FROM lottery_draw WHERE false")
    with TestClient(app) as client:
        assert client.get("/api/v1/utils/readiness/").json() == {"status": "ready"}
        login = client.post("/api/v1/login/access-token", data={
            "username": os.environ["FIRST_SUPERUSER"],
            "password": os.environ["FIRST_SUPERUSER_PASSWORD"],
        })
        assert login.status_code == 200
        headers = {"Authorization": "Bearer " + login.json()["access_token"]}
        status = client.get("/api/v1/analytics/data-status/lotofacil", headers=headers)
        assert status.status_code == 200
        assert status.json()["freshness_guaranteed"] is False
        assert client.post("/api/v1/private/users/", json={}).status_code == 404
    class Offline:
        def execute(self, _):
            raise RuntimeError("sensitive DB diagnostic")
    app.dependency_overrides[get_db] = lambda: Offline()
    try:
        with TestClient(app) as client:
            response = client.get("/api/v1/utils/readiness/")
            assert response.status_code == 503
            assert response.json() == {"detail": "Service unavailable"}
    finally:
        app.dependency_overrides.pop(get_db, None)
    print("OK: roles segregadas, readiness, login, status autenticado, rotas privadas desligadas e 503 sanitizado.")


if __name__ == "__main__":
    main()
