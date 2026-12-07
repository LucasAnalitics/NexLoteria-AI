"""Aggregate historical randomness checks against a uniform independent null model.

No ticket generation, number ranking or predictions. Results are retrospective.
"""
from collections import Counter
from random import Random
from statistics import mean

from app.analytics.history import DrawRecord
from app.analytics.probability import MODALITIES


def _metrics(draws: list[set[int]], pool: range, size: int) -> tuple[float, float]:
    population = len(pool)
    n = len(draws)
    counts = Counter(number for draw in draws for number in draw)
    expected = n * size / population
    deviation = sum((counts[k] - expected) ** 2 / expected for k in pool)
    overlap = mean(len(a & b) for a, b in zip(draws, draws[1:]))
    return deviation, abs(overlap - size * size / population)


def audit(records: list[DrawRecord], modality: str, simulations: int = 499, seed: int = 2026) -> dict:
    rules = MODALITIES[modality]
    selected = sorted((r for r in records if r.modality == modality), key=lambda r: r.contest)
    if len(selected) < 20:
        raise ValueError("São necessários ao menos 20 concursos consecutivos")
    if len(selected) > 10000 or not 99 <= simulations <= 1999:
        raise ValueError("Limites de processamento excedidos")
    if any(b.contest != a.contest + 1 or b.drawn_on < a.drawn_on for a, b in zip(selected, selected[1:])):
        raise ValueError("Histórico contém lacunas, duplicatas ou datas fora de ordem")
    draws = [set(r.numbers) for r in selected]
    if any(len(d) != rules.draw or not all(x in rules.number_range for x in d) for d in draws):
        raise ValueError("Histórico possui dezenas inválidas")
    observed = _metrics(draws, rules.number_range, rules.draw)
    exceedances = [0, 0]
    rng = Random(seed)
    pool = rules.number_range
    for _ in range(simulations):
        synthetic = [set(rng.sample(pool, rules.draw)) for _ in draws]
        for i, statistic in enumerate(_metrics(synthetic, pool, rules.draw)):
            exceedances[i] += statistic >= observed[i]
    p = [(x + 1) / (simulations + 1) for x in exceedances]
    return {
        "modality": modality, "contests": len(selected), "first_contest": selected[0].contest,
        "last_contest": selected[-1].contest, "simulations": simulations, "seed": seed,
        "tests": [
            {"name": name, "statistic": statistic, "p_value": value,
             "p_adjusted": min(1.0, value * 2)}
            for name, statistic, value in zip(("frequency_dispersion", "consecutive_overlap"), observed, p)
        ],
        "note": "Testes retrospectivos com correção Bonferroni dentro da modalidade; não demonstram capacidade preditiva.",
    }
