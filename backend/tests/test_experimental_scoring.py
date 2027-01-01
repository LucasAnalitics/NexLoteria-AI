from datetime import date
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from app.analytics.experimental_scoring import score_draw
from app.analytics.prospective import PROTOCOL, WINDOW, _hash


def fixture():
    groups = {"uniform": [[list(range(1, 16)), list(range(2, 17))]]}
    payload = {
        "protocol": PROTOCOL, "first_target": 101,
        "last_target": 100 + WINDOW, "latest_observed_contest": 100,
        "latest_observed_date": "2026-01-01",
        "groups_sha256": {k: _hash(v) for k, v in groups.items()},
    }
    return groups, {"payload": payload, "commitment_sha256": _hash(payload)}


def test_score_single_draw():
    groups, commitment = fixture()
    record = SimpleNamespace(numbers=range(1, 16), drawn_on=date(2026, 1, 2),
                             source_sha256="a" * 64)
    with patch("app.analytics.experimental_scoring.fixed_groups", return_value=groups), patch(
        "app.analytics.experimental_scoring.parse_response", return_value=record
    ) as parser:
        result = score_draw(commitment, 101, b"fixture")
    parser.assert_called_once_with(b"fixture", "lotofacil", 101)
    assert result["methods"]["uniform"]["hits"] == [[15, 14]]
    assert result["methods"]["uniform"]["histogram"]["15"] == 1
    assert result["methods"]["uniform"]["games"] == 2


def test_reject_outside_window():
    _, commitment = fixture()
    with pytest.raises(ValueError):
        score_draw(commitment, 100, b"")


def test_reject_tampering():
    _, commitment = fixture()
    commitment["payload"]["first_target"] = 102
    with pytest.raises(ValueError):
        score_draw(commitment, 102, b"")


def test_reject_changed_groups():
    _, commitment = fixture()
    with patch("app.analytics.experimental_scoring.fixed_groups", return_value={}):
        with pytest.raises(ValueError):
            score_draw(commitment, 101, b"")
