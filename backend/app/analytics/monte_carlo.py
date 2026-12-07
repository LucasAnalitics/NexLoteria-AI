"""Reproducible offline simulation of fixed numerical portfolios.

All strategies see the same uniform independent virtual draws. Uncertainty
is estimated across draws, not across the dependent groups within each draw.
"""
from collections import Counter
from hashlib import sha256
import json
from math import sqrt
from random import Random

from app.analytics.generator import generate
from app.analytics.portfolio import GAMES_PER_PORTFOLIO, SEEDS, STRATEGIES
from app.analytics.probability import MODALITIES, distribution

PROTOCOL = "paired-uniform-monte-carlo-v1"
DRAW_SEED = 27012026
DEFAULT_DRAWS = 200_000
MAX_DRAWS = 1_000_000


def _mask(numbers: list[int]) -> int:
    return sum(1 << n for n in numbers)


def _observe(draw: int, groups: list[list[int]], tiers: frozenset[int]) -> tuple[int, Counter[int], int]:
    winning_groups = winning_tickets = 0
    covered_tiers: Counter[int] = Counter()
    for group in groups:
        matches = [(ticket & draw).bit_count() for ticket in group]
        awards = [k for k in matches if k in tiers]
        winning_groups += bool(awards)
        winning_tickets += len(awards)
        covered_tiers.update(set(awards))
    return winning_groups, covered_tiers, winning_tickets


def simulate(modality: str, draws: int = DEFAULT_DRAWS) -> dict:
    """Compare fixed portfolios without changing the live generator."""
    rules = MODALITIES[modality]
    if type(draws) is not int or not 2 <= draws <= MAX_DRAWS:
        raise ValueError("Quantidade de sorteios virtuais inválida")
    fixed = {
        strategy: [generate(modality, GAMES_PER_PORTFOLIO, strategy, seed=s)["games"] for s in SEEDS]
        for strategy in STRATEGIES
    }
    groups = {strategy: [[_mask(game) for game in group] for group in sets]
              for strategy, sets in fixed.items()}
    tiers = frozenset(rules.prize_matches)
    rng = Random(DRAW_SEED)
    totals = {strategy: 0 for strategy in STRATEGIES}
    tickets = dict(totals)
    by_tier = {strategy: Counter() for strategy in STRATEGIES}
    difference_sum = difference_squared_sum = nonzero = 0
    for _ in range(draws):
        actual = _mask(rng.sample(rules.number_range, rules.draw))
        counts = {}
        for strategy in STRATEGIES:
            groups_won, tier_counts, tickets_won = _observe(actual, groups[strategy], tiers)
            counts[strategy] = groups_won
            totals[strategy] += groups_won
            tickets[strategy] += tickets_won
            by_tier[strategy].update(tier_counts)
        difference = counts["diversity"] - counts["uniform"]
        difference_sum += difference
        difference_squared_sum += difference * difference
        nonzero += difference != 0

    n = draws * len(SEEDS)
    delta = difference_sum / n
    # Paired sample mean of the difference in fraction of winning groups per draw.
    variance = max(0, (difference_squared_sum - difference_sum**2 / draws) / (draws - 1))
    se = sqrt(variance / draws) / len(SEEDS)
    # Normal approximation is not informative for degenerate or rare differences.
    interval = [max(-1., delta - 1.96 * se), min(1., delta + 1.96 * se)] if nonzero >= 30 and se > 0 else None
    exact_expected = float(GAMES_PER_PORTFOLIO * sum(p for k, p in distribution(rules).items() if k in tiers))
    return {
        "protocol": PROTOCOL,
        "data_origin": "synthetic_uniform_independent",
        "modality": modality,
        "scope": rules.scope,
        "virtual_draws": draws,
        "draw_seed": DRAW_SEED,
        "portfolio_seeds": list(SEEDS),
        "portfolios_per_strategy": len(SEEDS),
        "games_per_portfolio": GAMES_PER_PORTFOLIO,
        "group_draw_observations_per_strategy": n,
        "expected_awarded_tickets_per_group": exact_expected,
        "strategies": {
            strategy: {
                "groups_with_any_award": totals[strategy],
                "groups_without_award": n - totals[strategy],
                "any_award_rate": totals[strategy] / n,
                "awarded_tickets_per_group": tickets[strategy] / n,
                "tiers": [{"matches": k, "groups_with_tier": by_tier[strategy][k],
                           "rate": by_tier[strategy][k] / n} for k in rules.prize_matches],
                "portfolio_sha256": sha256(json.dumps(fixed[strategy], separators=(",", ":")).encode()).hexdigest(),
            } for strategy in STRATEGIES
        },
        "paired_difference": {
            "diversity_minus_uniform": delta,
            "approximate_95_interval": interval,
            "nonzero_draw_differences": nonzero,
        },
        "note": (
            "Sorteios virtuais, não resultados da Caixa. As taxas estimam a cobertura dos grupos fixos "
            "sob o modelo uniforme; não medem capacidade de prever sorteios nem generalizam para todos "
            "os grupos produzidos pelo gerador. O intervalo aproximado é por sorteio, condicional aos "
            "grupos fixos, sem ajuste para comparações múltiplas. Zero observações não significa "
            "probabilidade zero. Faixas podem se sobrepor. Sem estimativa de retorno financeiro."
        ),
    }
