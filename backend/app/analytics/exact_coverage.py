"""Exact enumeration of finite draw spaces for offline research.

NumPy >=2 is an optional offline dependency; no API calls this module.
Results are counts, not forecasts or guarantees of an individual prize.
"""
from itertools import combinations
from math import comb
from typing import Iterable


def all_masks(population: int, draw_size: int):
    import numpy as np
    if type(population) is not int or type(draw_size) is not int or not 1 <= draw_size <= population <= 31:
        raise ValueError("Universo inválido")
    total = comb(population, draw_size)
    if total > 4_000_000:
        raise ValueError("Universo excede limite de pesquisa")
    return np.fromiter((sum(1 << n for n in draw) for draw in combinations(range(population), draw_size)), dtype=np.uint32, count=total)


def enumerate_group(outcomes, games: Iterable[Iterable[int]], *, population: int, draw_size: int, ticket_size: int, minimum: int) -> dict:
    import numpy as np
    if not 1 <= minimum <= min(draw_size,ticket_size) <= max(draw_size,ticket_size) <= population <= 31:
        raise ValueError("Regras inválidas")
    group = [tuple(g) for g in games]
    if not 1 <= len(group) <= 10 or any(len(g)!=ticket_size or len(set(g))!=ticket_size or any(type(n) is not int or not 1<=n<=population for n in g) for g in group):
        raise ValueError("Combinações inválidas")
    masks = [sum(1 << (n-1) for n in g) for g in group]
    if len(set(masks)) != len(masks):
        raise ValueError("Combinações repetidas")
    if len(outcomes)!=comb(population,draw_size):
        raise ValueError("Universo incompleto")
    # The caller supplies the full enumeration from all_masks, with no duplicates.
    flags = np.zeros(len(outcomes),dtype=np.uint32)
    total_awards = 0
    for mask in masks:
        matches = np.bitwise_count(outcomes & np.uint32(mask))
        winning = matches >= minimum
        total_awards += int(np.count_nonzero(winning))
        # One bit per exact tier reached by any ticket in this group.
        flags[winning] |= np.left_shift(np.uint32(1), (matches[winning]-minimum).astype(np.uint32))
    tiers = [{"matches":k,"outcomes_with_tier":int(np.count_nonzero(flags & np.uint32(1 << (k-minimum))))} for k in range(minimum,min(draw_size,ticket_size)+1)]
    any_award = int(np.count_nonzero(flags))
    return {
        "outcomes":len(outcomes),
        "outcomes_with_any_award":any_award,
        "outcomes_without_award":len(outcomes)-any_award,
        "ticket_award_events":total_awards,
        "tiers":tiers,
        "at_least":[{"matches":k,"outcomes_with_threshold":int(np.count_nonzero(flags >> (k-minimum)))} for k in range(minimum,min(draw_size,ticket_size)+1)],
    }
