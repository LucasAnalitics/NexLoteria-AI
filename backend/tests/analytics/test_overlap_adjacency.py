from app.analytics.descriptive import historical_summary


def test_overlap_excludes_missing_contests():
    first = list(range(1, 16))
    second = list(range(11, 26))
    result = historical_summary("lotofacil", [first, first, second], [1, 3, 4])
    audit = result["retrospective"]
    assert audit["adjacency_verified"] is True
    assert audit["excluded_nonadjacent"] == 1
    assert audit["overall"]["count"] == 1
    assert audit["overall"]["mean"] == 5
    assert sum(row["observed"] for row in audit["distribution"]) == 1


def test_overlap_without_contest_metadata_is_not_verified():
    result = historical_summary("lotofacil", [list(range(1, 16))] * 2)
    assert result["retrospective"]["adjacency_verified"] is False
