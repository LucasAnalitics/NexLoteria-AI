"""Experimental Lotofácil combinatorial methods, independent of draw history.

The objective minimizes exact pairwise overlap of numerical-prize events.
It is a Bonferroni lower-bound objective, not exact union coverage or prediction.
No method is enabled in the customer-facing generator by this module.
"""
from functools import lru_cache
from itertools import combinations
from math import comb, exp
from random import Random

POPULATION = 25
TICKET = DRAW = 15
MINIMUM = 11
GAMES = 5
POOL = tuple(range(1, POPULATION + 1))
TOTAL = comb(POPULATION, DRAW)
METHODS = ("cyclic_wheel", "greedy", "genetic", "annealing")


@lru_cache(maxsize=11)
def joint_award_count(overlap: int) -> int:
    """Count outcomes in which both tickets reach >=11 matches, exactly."""
    if type(overlap) is not int or not 5 <= overlap <= 15:
        raise ValueError("Interseção inválida")
    common, exclusive, outside = overlap, TICKET - overlap, POPULATION - 2*TICKET + overlap
    total = 0
    for a in range(common+1):
        for b in range(exclusive+1):
            for c in range(exclusive+1):
                d = DRAW - a - b - c
                if 0 <= d <= outside and a+b >= MINIMUM and a+c >= MINIMUM:
                    total += comb(common,a)*comb(exclusive,b)*comb(exclusive,c)*comb(outside,d)
    return total


def _mask(game):
    return sum(1 << n for n in game)


def _cost(group: tuple[int, ...]) -> int:
    return sum(joint_award_count((a & b).bit_count()) for a,b in combinations(group,2))


def _sample(rng: Random) -> int:
    return _mask(rng.sample(POOL,TICKET))


def _distinct(rng: Random, existing: tuple[int,...]) -> int:
    for _ in range(100):
        candidate = _sample(rng)
        if candidate not in existing:
            return candidate
    raise RuntimeError("Falha ao obter combinação distinta")


def _greedy(rng: Random) -> tuple[int,...]:
    group: tuple[int,...] = ()
    for _ in range(GAMES):
        candidates = [_distinct(rng,group) for _ in range(64)]
        group += (min(candidates,key=lambda n: sum(joint_award_count((n & a).bit_count()) for a in group)),)
    return group


def _mutate(group: tuple[int,...], rng: Random) -> tuple[int,...]:
    index = rng.randrange(GAMES)
    original = group[index]
    for _ in range(100):
        remove = rng.choice([n for n in POOL if original & (1 << n)])
        add = rng.choice([n for n in POOL if not original & (1 << n)])
        candidate = original ^ (1 << remove) ^ (1 << add)
        if candidate not in group:
            return group[:index] + (candidate,) + group[index+1:]
    return group


def _genetic(rng: Random) -> tuple[int,...]:
    population = [_greedy(rng) for _ in range(8)]
    for _ in range(40):
        elites = sorted(population,key=_cost)[:4]
        children = []
        for _ in range(8):
            a,b = rng.sample(elites,2)
            mixed = list(dict.fromkeys(a[:2]+b[2:]))
            while len(mixed)<GAMES:
                mixed.append(_distinct(rng,tuple(mixed)))
            children.append(_mutate(tuple(mixed),rng))
        population = elites + children
    return min(population,key=_cost)


def _annealing(rng: Random) -> tuple[int,...]:
    current = best = _greedy(rng)
    current_cost = best_cost = _cost(current)
    for step in range(600):
        candidate = _mutate(current,rng)
        candidate_cost = _cost(candidate)
        temperature = 5000 * (0.001 ** (step/599))
        delta = candidate_cost - current_cost
        if delta <= 0 or rng.random() < exp(-delta/temperature):
            current,current_cost = candidate,candidate_cost
        if current_cost < best_cost:
            best,best_cost = current,current_cost
    return best


def research_group(method: str, seed: int) -> dict:
    rng = Random(seed)
    if method == "cyclic_wheel":
        perm = rng.sample(POOL,POPULATION)
        group = tuple(_mask([perm[(start+i)%POPULATION] for i in range(TICKET)]) for start in range(0,POPULATION,5))
    elif method == "greedy":
        group = _greedy(rng)
    elif method == "genetic":
        group = _genetic(rng)
    elif method == "annealing":
        group = _annealing(rng)
    else:
        raise ValueError("Método experimental inválido")
    assert len(group)==len(set(group))==GAMES
    assert all(g.bit_count()==TICKET for g in group)
    individual = joint_award_count(TICKET)
    cost = _cost(group)
    return {
        "games": [[n for n in POOL if g & (1<<n)] for g in group],
        "pairwise_joint_award_count": cost,
        "bonferroni_lower_bound": max(0,GAMES*individual-cost)/TOTAL,
    }
