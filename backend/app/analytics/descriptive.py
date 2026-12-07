from collections import Counter
from itertools import combinations

from app.analytics.probability import MODALITIES


def historical_summary(modality, draws):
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
        "expected_frequency": rules.draw / rules.population,
        "numbers": [
            {"number": n, "count": counts[n], "frequency": counts[n] / size if size else None,
             "observed_gap": size - 1 - last_seen[n] if n in last_seen else None}
            for n in rules.number_range
        ],
        "pairs": [{"numbers": list(pair), "count": count}
                  for pair, count in sorted(pairs.items(), key=lambda item: (-item[1], item[0]))[:10]],
    }
