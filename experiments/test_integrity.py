from datetime import date
from types import SimpleNamespace

from app.analytics.integrity import compare_reference


def record(contest, numbers=(1, 2), drawn_on=date(2026, 1, 1)):
    return SimpleNamespace(modality="lotofacil", contest=contest, numbers=numbers, drawn_on=drawn_on)


def test_reconciliation():
    refs = [record(1), record(2), record(3), record(4)]
    stored = {("lotofacil", 1): record(1, (2, 1)),
              ("lotofacil", 2): record(2, (1, 3)),
              ("lotofacil", 3): record(3, drawn_on=date(2026, 1, 2))}
    result = compare_reference(refs, stored)
    assert result["matched"] == 1
    assert result["missing"] == [{"modality": "lotofacil", "contest": 4}]
    assert [r["fields"] for r in result["divergent"]] == [["dezenas"], ["data"]]
    assert result["officially_verified"] is False


def test_empty_reference():
    assert compare_reference([], {})["reference_count"] == 0
