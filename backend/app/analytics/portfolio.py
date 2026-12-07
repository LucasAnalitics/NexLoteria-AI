"""Retrospective numerical portfolio comparison, with a fixed test protocol.

The generated groups do not use draw data. Results are descriptive counts,
not forecasts, rankings or a selection rule for future combinations.
"""
from collections import Counter
from hashlib import sha256
import json

from app.analytics.generator import generate
from app.analytics.history import DrawRecord
from app.analytics.probability import MODALITIES, Modality

PROTOCOL = "fixed-portfolio-holdout-v1"
SEEDS = tuple(range(8001, 8009))
GAMES_PER_PORTFOLIO = 5
STRATEGIES = ("uniform", "diversity")


def _measure(draws: list[set[int]], portfolios: list[list[set[int]]], rules: Modality) -> dict:
    tier_portfolios: Counter[int] = Counter()
    tier_tickets: Counter[int] = Counter()
    any_prize = 0
    for draw in draws:
        for portfolio in portfolios:
            matches = [len(game & draw) for game in portfolio]
            prizes = [n for n in matches if n in rules.prize_matches]
            tier_tickets.update(prizes)
            tier_portfolios.update(set(prizes))
            any_prize += bool(prizes)
    observations = len(draws) * len(portfolios)
    return {
        "portfolio_draw_observations": observations,
        "ticket_draw_observations": observations * len(portfolios[0]),
        "portfolios_with_any_numerical_prize": any_prize,
        "portfolios_without_numerical_prize": observations - any_prize,
        "tickets_with_numerical_prize": sum(tier_tickets.values()),
        "tiers": [
            {
                "matches": k,
                "portfolios_with_tier": tier_portfolios[k],
                "tickets_with_tier": tier_tickets[k],
            }
            for k in rules.prize_matches
        ],
    }


def portfolio_report(holdout: list[DrawRecord], modality: str) -> dict:
    """Evaluate predeclared portfolios on the validated reserved draw sequence.

    Call only after the laboratory quality gate and chronological split.
    The 8 groups are reused on each draw; never treat group-draw observations
    as independent samples. No financial outcomes are estimated.
    """
    rules = MODALITIES[modality]
    if not 60 <= len(holdout) <= 3000:
        raise ValueError("Amostra reservada inválida")
    if any(
        r.modality != modality or r.contest <= 0
        or len(r.numbers) != rules.draw or len(set(r.numbers)) != rules.draw
        or any(type(n) is not int or n not in rules.number_range for n in r.numbers)
        for r in holdout
    ) or any(b.contest != a.contest + 1 or b.drawn_on < a.drawn_on for a, b in zip(holdout, holdout[1:])):
        raise ValueError("Concursos reservados inválidos")

    draws = [set(r.numbers) for r in holdout]
    strategies = {}
    for strategy in STRATEGIES:
        fixed = [generate(modality, GAMES_PER_PORTFOLIO, strategy, seed=seed)["games"] for seed in SEEDS]
        groups = [[set(game) for game in portfolio] for portfolio in fixed]
        metrics = _measure(draws, groups, rules)
        metrics["portfolio_sha256"] = sha256(json.dumps(fixed, separators=(",", ":")).encode()).hexdigest()
        strategies[strategy] = metrics
    return {
        "protocol": PROTOCOL,
        "scope": rules.scope,
        "holdout_draws": len(draws),
        "first_contest": holdout[0].contest,
        "last_contest": holdout[-1].contest,
        "portfolios_per_strategy": len(SEEDS),
        "games_per_portfolio": GAMES_PER_PORTFOLIO,
        "seed_list": list(SEEDS),
        "strategies": strategies,
        "note": (
            "Contagens retrospectivas de grupos fixos, com o mesmo número de combinações por método. "
            "Um concurso é comparado com vários grupos; essas observações não são independentes. "
            "Um grupo pode alcançar várias faixas no mesmo concurso. Frequências observadas não "
            "são probabilidades futuras, nem garantias de prêmio ou lucro. Componentes não numéricos "
            "e valores financeiros não avaliados. Nenhuma estratégia é promovida automaticamente."
        ),
    }
