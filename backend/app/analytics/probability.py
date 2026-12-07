"""Exact overlap distributions under a uniform independent draw."""
from dataclasses import dataclass
from fractions import Fraction
from math import comb


@dataclass(frozen=True)
class Modality:
    label: str
    population: int
    draw: int
    ticket: int
    minimum_prize: int
    first_number: int = 1
    additional_prize_matches: tuple[int, ...] = ()
    scope: str = "dezenas"

    @property
    def number_range(self) -> range:
        return range(self.first_number, self.first_number + self.population)

    @property
    def prize_matches(self) -> tuple[int, ...]:
        return tuple(range(self.draw, self.minimum_prize - 1, -1)) + self.additional_prize_matches


MODALITIES = {
    "lotofacil": Modality("Lotofácil", 25, 15, 15, 11),
    "megasena": Modality("Mega-Sena", 60, 6, 6, 4),
    "quina": Modality("Quina", 80, 5, 5, 2),
    "lotomania": Modality("Lotomania", 100, 20, 50, 15, first_number=0, additional_prize_matches=(0,)),
    "timemania": Modality("Timemania", 80, 7, 10, 3, scope="dezenas; Time do Coração não incluído"),
    "diadesorte": Modality("Dia de Sorte", 31, 7, 7, 4, scope="dezenas; Mês de Sorte não incluído"),
}


def distribution(modality: Modality) -> dict[int, Fraction]:
    """Hypergeometric law; the identity of selected numbers is irrelevant."""
    n, d, t = modality.population, modality.draw, modality.ticket
    return {
        k: Fraction(comb(t, k) * comb(n - t, d - k), comb(n, d))
        for k in range(max(0, d - (n - t)), min(t, d) + 1)
    }


def describe(modality_id: str) -> dict:
    modality = MODALITIES[modality_id]
    probabilities = distribution(modality)
    return {
        "modality": modality.label,
        "total_combinations": comb(modality.population, modality.draw),
        "scope": modality.scope,
        "tiers": [
            {
                "matches": k,
                "probability": float(p),
                "one_in": float(1 / p),
                "main_prize": k == modality.draw,
            }
            for k, p in reversed(list(probabilities.items()))
            if k in modality.prize_matches
        ],
        "model": "uniform_independent",
    }
