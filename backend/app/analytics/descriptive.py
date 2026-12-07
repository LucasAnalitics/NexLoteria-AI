from collections import Counter
from itertools import combinations
from math import comb, sqrt

from app.analytics.probability import MODALITIES


def historical_summary(modality, draws, contests=None):
    """Descriptive statistics over ordered, stored draws; no prediction."""
    rules = MODALITIES[modality]
    counts = Counter()
    pairs = Counter()
    last_seen = {}
    for index, numbers in enumerate(draws):
        counts.update(numbers)
        pairs.update(combinations(sorted(numbers), 2))
        for number in numbers:
            last_seen[number] = index
    size = len(draws)
    return {
        "sample_count": size,
        "retrospective": overlap_audit(rules, draws, contests),
        "expected_frequency": rules.draw / rules.population,
        "numbers": [
            {"number": n, "count": counts[n], "frequency": counts[n] / size if size else None,
             "observed_gap": size - 1 - last_seen[n] if n in last_seen else None}
            for n in rules.number_range
        ],
        "pairs": [{"numbers": list(pair), "count": count}
                  for pair, count in sorted(pairs.items(), key=lambda item: (-item[1], item[0]))[:10]],
    }


def overlap_audit(rules, draws, contests=None):
    """Compare overlap of successive stored draws against the uniform null.

    Missing contests mean successive records need not be adjacent contests.
    No number selection or forecast is performed.
    """
    expected = rules.draw ** 2 / rules.population
    p = rules.draw / rules.population
    variance = rules.draw * p * (1 - p) * (
        (rules.population - rules.draw) / (rules.population - 1)
    )
    if contests is not None and len(contests) != len(draws):
        raise ValueError("Contest and draw counts differ")
    overlaps = [
        len(set(a).intersection(b))
        for i, (a, b) in enumerate(zip(draws, draws[1:]))
        if contests is None or contests[i + 1] == contests[i] + 1
    ]
    excluded = max(0, len(draws) - 1) - len(overlaps)
    total = len(overlaps)
    lower = max(0, 2 * rules.draw - rules.population)
    distribution = [
        {"matches": k, "observed": overlaps.count(k),
         "expected": total * comb(rules.draw, k) * comb(rules.population - rules.draw, rules.draw - k)
         / comb(rules.population, rules.draw)}
        for k in range(lower, rules.draw + 1)
    ]
    def summarize(values):
        n = len(values)
        return {"count": n, "mean": sum(values) / n if n else None,
                "null_margin_95": 1.96 * sqrt(variance / n) if n >= 30 else None}
    split = total // 2
    return {"expected_mean": expected, "excluded_nonadjacent": excluded,
            "adjacency_verified": contests is not None, "overall": summarize(overlaps),
            "early": summarize(overlaps[:split]), "late": summarize(overlaps[split:]),
            "distribution": distribution}
