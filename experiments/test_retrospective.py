from app.analytics.descriptive import historical_summary


def test_retrospective_empty():
    result = historical_summary("lotofacil", [])["retrospective"]
    assert result["overall"]["mean"] is None
    assert result["overall"]["null_margin_95"] is None
    assert sum(row["observed"] for row in result["distribution"]) == 0


def test_retrospective_expected_distribution():
    rows = [list(range(1, 16)), list(range(2, 17)), list(range(1, 16))]
    result = historical_summary("lotofacil", rows)["retrospective"]
    assert result["overall"]["mean"] == 14
    assert result["expected_mean"] == 9
    assert result["early"]["count"] == result["late"]["count"] == 1
    assert abs(sum(row["expected"] for row in result["distribution"]) - 2) < 1e-12


def test_lotomania_uses_draw_size_not_ticket_size():
    result = historical_summary("lotomania", [list(range(20))] * 31)["retrospective"]
    assert result["expected_mean"] == 4
    assert result["overall"]["mean"] == 20
    assert result["overall"]["null_margin_95"] > 0
