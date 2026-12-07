from app.analytics.descriptive import historical_summary


def test_descriptive_counts():
    report = historical_summary("lotofacil", [list(range(1, 16)), list(range(2, 17))])
    assert report["sample_count"] == 2
    assert report["numbers"][0]["observed_gap"] == 1
    assert report["numbers"][1]["count"] == 2
    assert report["pairs"][0]["count"] == 2


def test_empty():
    report = historical_summary("lotofacil", [])
    assert report["numbers"][0]["frequency"] is None
    assert report["pairs"] == []
