"""Generate valid distinct numerical combinations, not a predictive model."""
from itertools import combinations
from math import comb
from random import Random, SystemRandom
from typing import Literal

from app.analytics.probability import MODALITIES

Strategy = Literal["uniform", "diversity"]
MAX_GAMES = 10
CANDIDATES = 48


def generate(modality: str, count: int, strategy: Strategy, *, seed: int | None = None) -> dict:
    rules = MODALITIES[modality]
    if type(count) is not int or not 1 <= count <= MAX_GAMES:
        raise ValueError("Quantidade inválida")
    if strategy not in ("uniform", "diversity"):
        raise ValueError("Estratégia inválida")
    rng = SystemRandom() if seed is None else Random(seed)
    games: list[tuple[int, ...]] = []
    seen: set[tuple[int, ...]] = set()
    used_pairs: set[tuple[int, int]] = set()
    for _ in range(count):
        candidates = set()
        for _ in range(CANDIDATES if strategy == "diversity" else 1):
            candidate = tuple(sorted(rng.sample(rules.number_range, rules.ticket)))
            if candidate not in seen:
                candidates.add(candidate)
        # Bounded collision recovery.
        for _ in range(100):
            if candidates:
                break
            candidate = tuple(sorted(rng.sample(rules.number_range, rules.ticket)))
            if candidate not in seen:
                candidates.add(candidate)
        if not candidates:
            raise RuntimeError("Não foi possível gerar combinação distinta")
        if strategy == "diversity":
            # Greedy coverage of distinct pairs, not a prize-probability estimate.
            candidate = max(sorted(candidates), key=lambda c: len(set(combinations(c, 2)) - used_pairs))
        else:
            candidate = next(iter(candidates))
        games.append(candidate)
        seen.add(candidate)
        used_pairs.update(combinations(candidate, 2))
    return {
        "modality": modality,
        "strategy": strategy,
        "scope": rules.scope,
        "games": [list(g) for g in games],
        "distinct_pairs": len(used_pairs),
        "possible_pairs": comb(rules.population, 2),
        "note": "Combinações válidas, não previsões. Diversidade mede pares distintos, não chance de premiação. Nenhum método torna uma combinação individual mais provável em sorteios uniformes independentes.",
    }
