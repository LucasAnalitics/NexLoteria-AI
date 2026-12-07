"""Release contract and feature gates against a disposable migrated database."""
import pytest
from fastapi.testclient import TestClient

from app.analytics.probability import MODALITIES
from app.core.config import settings
from app.core.release import VERSION


BASE = f"{settings.API_V1_STR}/analytics"


def test_public_release_contract(client: TestClient):
    response = client.get(f"{BASE}/release")
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"
    payload = response.json()
    assert payload["version"] == VERSION
    assert payload["channel"] == "beta"
    assert payload["predictive_advantage_validated"] is False
    assert payload["places_bets"] is False
    assert set(payload["allowed_strategies"]) <= {"uniform", "diversity"}


@pytest.mark.parametrize("modality", MODALITIES)
@pytest.mark.parametrize("strategy", ["uniform", "diversity"])
def test_valid_generation_contract(client: TestClient, normal_user_token_headers, monkeypatch, modality, strategy):
    monkeypatch.setattr(settings, "NEX_BETA_GENERATOR_ENABLED", True)
    res = client.get(f"{BASE}/combinations/{modality}?count=2&strategy={strategy}", headers=normal_user_token_headers)
    assert res.status_code == 200
    assert res.headers["Cache-Control"] == "no-store"
    payload = res.json()
    rules = MODALITIES[modality]
    assert payload["strategy"] == strategy
    assert len(payload["games"]) == 2
    assert len({tuple(game) for game in payload["games"]}) == 2
    for game in payload["games"]:
        assert len(game) == rules.ticket == len(set(game))
        assert all(n in rules.number_range for n in game)


@pytest.mark.parametrize("query", ["count=0", "count=11", "strategy=genetic", "strategy=annealing"])
def test_generator_rejects_unreleased_inputs(client: TestClient, normal_user_token_headers, query):
    assert client.get(f"{BASE}/combinations/lotofacil?{query}", headers=normal_user_token_headers).status_code == 422


def test_generator_requires_auth(client: TestClient):
    assert client.get(f"{BASE}/combinations/lotofacil").status_code in (401, 403)


def test_server_feature_gates(client: TestClient, normal_user_token_headers, monkeypatch):
    monkeypatch.setattr(settings, "NEX_BETA_GENERATOR_ENABLED", False)
    monkeypatch.setattr(settings, "NEX_BETA_RESEARCH_ENABLED", False)
    monkeypatch.setattr(settings, "NEX_PUBLIC_SIGNUP_ENABLED", False)
    payload = client.get(f"{BASE}/release").json()
    assert not payload["generator_enabled"] and not payload["research_enabled"]
    assert not payload["public_signup_enabled"] and payload["allowed_strategies"] == []
    assert client.get(f"{BASE}/combinations/lotofacil", headers=normal_user_token_headers).status_code == 503
    assert client.get(f"{BASE}/laboratory/lotofacil", headers=normal_user_token_headers).status_code == 503
    assert client.post(f"{settings.API_V1_STR}/users/signup", json={
        "email": "blocked-test@example.com", "password": "test-password-only",
        "full_name": "Blocked Test",
    }).status_code == 403
