"""Run only against a disposable migrated integration database."""
from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import delete
from sqlmodel import Session

from app.core.config import settings
from app.models import LotterySyncStatus
from app.sync.postgres import PostgresStore


def test_status_requires_authentication(client: TestClient):
    assert client.get(f"{settings.API_V1_STR}/analytics/data-status/lotofacil").status_code in (401, 403)


def test_worker_status_round_trip(client: TestClient, normal_user_token_headers: dict[str, str], db: Session):
    modality = "diadesorte"
    url = f"{settings.API_V1_STR}/analytics/data-status/{modality}"
    assert db.get(LotterySyncStatus, modality) is None, "Requires disposable DB"
    try:
        empty = client.get(url, headers=normal_user_token_headers).json()
        assert empty["last_attempt_state"] == "not_observed"
        assert empty["freshness_guaranteed"] is False
        dsn = str(settings.DATABASE_URL).replace("postgresql+psycopg://", "postgresql://")
        store = PostgresStore(dsn)
        stamp = datetime.now(UTC).replace(microsecond=0)
        store.record_status(modality, {"state": "ok", "latest_remote": 100}, stamp)
        store.record_status(modality, {"state": "source_error", "http_status": 429}, stamp + timedelta(seconds=1))
        store.record_status(modality, {"state": "ok", "latest_remote": 99}, stamp - timedelta(seconds=1))
        response = client.get(url, headers=normal_user_token_headers)
        assert response.status_code == 200
        assert response.headers["Cache-Control"] == "no-store"
        payload = response.json()
        assert payload["last_attempt_state"] == "provider_paused"
        assert payload["latest_remote_observed"] == 100
        assert datetime.fromisoformat(payload["last_success"]) == stamp
        assert payload["freshness_guaranteed"] is False
    finally:
        db.execute(delete(LotterySyncStatus).where(LotterySyncStatus.modality == modality))
        db.commit()
