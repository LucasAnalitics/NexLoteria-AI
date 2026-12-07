"""Conditional Monte Carlo calibration of the frozen marginal Brier benchmark.

Research only: aggregate diagnostics, no selections, tickets or financial claims.
"""
from collections import Counter
from math import isclose
from random import Random
from statistics import mean

from app.analytics.benchmark import benchmark, PRIOR_DRAWS, RECENT_DRAWS
from app.analytics.history import DrawRecord
from app.analytics.probability import MODALITIES

PROTOCOL = "frozen-brier-null-calibration-v1"
REPLICATES = 399
SEED = 20261207


def calibrate(records: list[DrawRecord], modality: str) -> dict:
    """Keep training fixed and simulate independent uniform holdout draws.

    One draw is the sampling unit; all models share each synthetic holdout.
    Lower-tail Monte Carlo p-values use the plus-one correction. Bonferroni
    controls the three predeclared comparisons within this modality only.
    """
    original = benchmark(records, modality)
    rules = MODALITIES[modality]
    rows = sorted((r for r in records if r.modality == modality),
                  key=lambda r: r.contest)
    cut = original["train"]["count"]
    training, held = rows[:cut], rows[cut:]
    p0 = rules.draw / rules.population
    pool = tuple(rules.number_range)

    def fit(train):
        counts = Counter(n for r in train for n in r.numbers)
        return tuple((counts[n] + PRIOR_DRAWS * p0) /
                     (len(train) + PRIOR_DRAWS) for n in pool)

    long, recent = fit(training), fit(training[-RECENT_DRAWS:])
    models = {
        "historical_frequency": long,
        "recent_frequency": recent,
        "equal_weight_ensemble": tuple((a + b) / 2 for a, b in zip(long, recent)),
    }
    weights = [tuple(p - p0 for p in v) for v in models.values()]
    # Brier delta for a holdout: sum(p_i^2-p0^2)/N -
    # 2 * sum_i((p_i-p0)*observed_frequency_i)/N.
    constants = [mean(p*p-p0*p0 for p in v) for v in models.values()]
    index = {n: i for i, n in enumerate(pool)}
    observed_counts = [0] * len(pool)
    for row in held:
        for n in row.numbers:
            observed_counts[index[n]] += 1

    def deltas(counts):
        return [c - 2 * sum(w * n for w, n in zip(v, counts)) /
                (len(pool) * len(held)) for c, v in zip(constants, weights)]

    actual = deltas(observed_counts)
    for name, delta in zip(models, actual):
        if not isclose(delta, original["models"][name]["brier_delta_vs_uniform"],
                       rel_tol=1e-9, abs_tol=1e-12):
            raise RuntimeError("Calibração incompatível com benchmark congelado")

    rng = Random(SEED)
    samples = [[] for _ in models]
    for _ in range(REPLICATES):
        counts = [0] * len(pool)
        for _ in held:
            for i in rng.sample(range(len(pool)), rules.draw):
                counts[i] += 1
        for bucket, delta in zip(samples, deltas(counts)):
            bucket.append(delta)

    metrics = {}
    for name, observed, sample in zip(models, actual, samples):
        ordered = sorted(sample)
        p = (1 + sum(x <= observed + 1e-12 for x in sample)) / (REPLICATES + 1)
        metrics[name] = {
            "observed_brier_delta": observed,
            "null_mean": mean(sample),
            "null_central_95_percent": [
                ordered[int(.025 * (REPLICATES - 1))],
                ordered[int(.975 * (REPLICATES - 1))],
            ],
            "monte_carlo_lower_tail_p": p,
            "bonferroni_adjusted_p": min(1.0, len(models) * p),
        }
    return {
        "protocol": PROTOCOL,
        "base_protocol": original["protocol"],
        "modality": modality,
        "canonical_data_sha256": original["canonical_data_sha256"],
        "train": original["train"],
        "holdout": original["holdout"],
        "null": "independent_uniform_draws_conditional_on_fixed_training",
        "replicates": REPLICATES,
        "seed": SEED,
        "comparison_count": len(models),
        "models": metrics,
        "note": ("Diagnóstico retrospectivo de erro marginal. Intervalo central da "
                 "distribuição nula, não intervalo de confiança do efeito. Correção "
                 "apenas entre três modelos da mesma modalidade. Não comprova previsão, "
                 "não avalia premiação/lucro e não recomenda apostas. Validação "
                 "prospectiva independente continua necessária."),
    }
