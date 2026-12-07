"""Offline, aggregate holdout benchmark of marginal probability models.

No combinations, per-number outputs, recommendations or betting decisions.
The protocol is fixed before observing test data.
"""
from collections import Counter
from hashlib import sha256
from math import isfinite, log
from statistics import mean

from app.analytics.history import DrawRecord
from app.analytics.probability import MODALITIES

PROTOCOL = "frozen-holdout-v1"
PRIOR_DRAWS = 20
RECENT_DRAWS = 50


def _scores(probabilities: tuple[float, ...], actual: tuple[bool, ...]) -> tuple[float, float]:
    return (
        mean((p - y) ** 2 for p, y in zip(probabilities, actual)),
        -mean(log(p) if y else log(1 - p) for p, y in zip(probabilities, actual)),
    )


def benchmark(records: list[DrawRecord], modality: str) -> dict:
    """Fit on first 70% and score frozen candidates on the remaining 30%.

    Each score is averaged first over all marginal events in a draw,
    then over holdout draws. No inference of a joint draw distribution.
    """
    rules = MODALITIES[modality]
    selected = sorted((r for r in records if r.modality == modality), key=lambda r: r.contest)
    if not 200 <= len(selected) <= 10000:
        raise ValueError("São necessários 200 a 10.000 concursos consecutivos")
    if selected[0].contest < 1 or any(
        b.contest != a.contest + 1 or b.drawn_on < a.drawn_on
        for a, b in zip(selected, selected[1:])
    ):
        raise ValueError("Histórico contém lacunas, duplicatas ou datas fora de ordem")
    pool = rules.number_range
    for record in selected:
        if (len(record.numbers) != rules.draw
                or len(set(record.numbers)) != rules.draw
                or any(type(n) is not int or n not in pool for n in record.numbers)):
            raise ValueError("Histórico possui dezenas inválidas")
    cut = len(selected) * 7 // 10
    train, holdout = selected[:cut], selected[cut:]
    p0 = rules.draw / rules.population

    def fit(rows: list[DrawRecord]) -> tuple[float, ...]:
        counts = Counter(n for r in rows for n in r.numbers)
        return tuple((counts[n] + PRIOR_DRAWS * p0) / (len(rows) + PRIOR_DRAWS) for n in pool)

    long = fit(train)
    recent = fit(train[-RECENT_DRAWS:])
    candidates = {
        "uniform": (p0,) * rules.population,
        "historical_frequency": long,
        "recent_frequency": recent,
        "equal_weight_ensemble": tuple((a + b) / 2 for a, b in zip(long, recent)),
    }
    observed = [set(r.numbers) for r in holdout]
    actual = [tuple(n in draw for n in pool) for draw in observed]
    metrics = {}
    for label, probabilities in candidates.items():
        results = [_scores(probabilities, outcomes) for outcomes in actual]
        metrics[label] = {
            "brier": mean(a for a, _ in results),
            "marginal_log_loss": mean(b for _, b in results),
        }
    baseline = metrics["uniform"]
    for values in metrics.values():
        values["brier_delta_vs_uniform"] = values["brier"] - baseline["brier"]
        values["log_loss_delta_vs_uniform"] = values["marginal_log_loss"] - baseline["marginal_log_loss"]
        assert all(isfinite(v) for v in values.values())

    canonical = "\n".join(
        f"{r.modality},{r.contest},{r.drawn_on.isoformat()},{' '.join(map(str, sorted(r.numbers)))}"
        for r in selected
    ).encode("utf-8")
    return {
        "protocol": PROTOCOL,
        "modality": modality,
        "canonical_data_sha256": sha256(canonical).hexdigest(),
        "train": {"count": len(train), "first": train[0].contest, "last": train[-1].contest},
        "holdout": {"count": len(holdout), "first": holdout[0].contest, "last": holdout[-1].contest},
        "prior_draws": PRIOR_DRAWS,
        "recent_draws": RECENT_DRAWS,
        "models": metrics,
        "note": ("Avaliação descritiva retrospectiva de probabilidades marginais; diferenças "
                 "não comprovam capacidade preditiva nem vantagens em faixas de prêmio. "
                 "Sem ajuste no conjunto de teste, seleção de modelo ou recomendações."),
    }
