"""Reproducible experiment: compare simulated overlaps with exact frequencies.

No ticket numbers are output. No real wagers are placed.
"""
from collections import Counter
from random import Random

from app.analytics.probability import MODALITIES, distribution


def simulate(modality_id: str, trials: int = 100_000, seed: int = 2026) -> dict[int, int]:
    m = MODALITIES[modality_id]
    rng = Random(seed)
    fixed_reference = set(list(m.number_range)[:m.ticket])
    return dict(Counter(
        len(fixed_reference.intersection(rng.sample(m.number_range, m.draw)))
        for _ in range(trials)
    ))


if __name__ == "__main__":
    for key, modality in MODALITIES.items():
        trials = 100_000
        counts = simulate(key, trials)
        expected = sum(k * p for k, p in distribution(modality).items())
        observed = sum(k * count for k, count in counts.items()) / trials
        print(f"{modality.label}: média teórica={float(expected):.4f}, simulada={observed:.4f}")
