"""Regression tests for read-only Caixa consultation failure diagnostics."""
from urllib.error import HTTPError, URLError

import pytest
from fastapi import HTTPException

from app.api.routes.analytics import official_check


@pytest.mark.parametrize(
    ("error", "message"),
    [
        (HTTPError("https://example.invalid", 403, "private upstream text", {}, None), "HTTP 403"),
        (TimeoutError("private upstream text"), "Tempo limite"),
        (URLError(ConnectionResetError("private upstream text")), "ConnectionResetError"),
        (ValueError("private upstream text"), "Resposta Caixa inválida"),
    ],
)
def test_official_check_diagnostics(monkeypatch, error, message):
    def fail(*args):
        raise error

    monkeypatch.setattr("app.analytics.caixa.fetch", fail)
    # No session is available: any database access on failure would fail this test.
    with pytest.raises(HTTPException) as caught:
        official_check("lotofacil", None, 3840)
    assert caught.value.status_code == 503
    assert message in caught.value.detail
    assert "nenhuma gravação" in caught.value.detail
    assert "private upstream text" not in caught.value.detail
