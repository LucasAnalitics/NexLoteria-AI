"""Experimental multi-objective search; no historical data or live bets."""
from functools import lru_cache
from itertools import combinations
from math import comb, lcm, exp
from random import Random

from app.analytics.optimization import POOL, GAMES, _mask, _mutate, _distinct, research_group
from app.analytics.probability import MODALITIES, distribution

PROFILES = {"hybrid11": (1,0,0,0), "hybrid_balanced": (4,2,1,1)}
THRESHOLDS = (11,12,13,14)
TOTAL = comb(25,15)


@lru_cache(maxsize=44)
def joint_threshold(overlap: int, threshold: int) -> int:
    if type(overlap) is not int or not 5<=overlap<=15 or threshold not in THRESHOLDS:
        raise ValueError("Parâmetros inválidos")
    exclusive=15-overlap
    outside=overlap-5
    total=0
    for a in range(overlap+1):
        for b in range(exclusive+1):
            for c in range(exclusive+1):
                d=15-a-b-c
                if 0<=d<=outside and min(a+b,a+c)>=threshold:
                    total+=comb(overlap,a)*comb(exclusive,b)*comb(exclusive,c)*comb(outside,d)
    return total


@lru_cache(maxsize=2)
def normalized_penalties(profile: str) -> tuple[int,...]:
    if profile not in PROFILES:
        raise ValueError("Perfil inválido")
    law=distribution(MODALITIES["lotofacil"])
    individual=[int(TOTAL*sum(p for k,p in law.items() if k>=t)) for t in THRESHOLDS]
    scale=lcm(*individual)
    return tuple(sum(w*(scale//n)*joint_threshold(overlap,t) for t,w,n in zip(THRESHOLDS,PROFILES[profile],individual)) for overlap in range(5,16))


def objective(group: tuple[int,...], profile: str) -> int:
    penalties=normalized_penalties(profile)
    return sum(penalties[(a&b).bit_count()-5] for a,b in combinations(group,2))


def hybrid_group(profile: str, seed: int) -> dict:
    """Elitist crossover + annealing, minimizing normalized pair overlaps."""
    if profile not in PROFILES or type(seed) is not int:
        raise ValueError("Perfil ou semente inválida")
    rng=Random(seed+14000)
    initial=[tuple(_mask(g) for g in research_group(m,seed)["games"]) for m in ("greedy","genetic","annealing")]
    key=lambda g: objective(g,profile)
    best=min(initial,key=key)
    initial_cost=key(best)
    elites=initial
    for _ in range(24):
        children=[]
        for _ in range(6):
            a,b=rng.sample(elites,2)
            mixed=list(dict.fromkeys(a[:2]+b[2:]))
            while len(mixed)<GAMES:
                mixed.append(_distinct(rng,tuple(mixed)))
            children.append(_mutate(tuple(mixed),rng))
        elites=sorted(elites+children,key=key)[:3]
        if key(elites[0])<key(best):
            best=elites[0]
    current=best
    current_cost=key(current)
    temperature=max(1,max(normalized_penalties(profile))/20)
    for step in range(500):
        candidate=_mutate(current,rng)
        cost=key(candidate)
        delta=cost-current_cost
        t=temperature*(0.001**(step/499))
        if delta<=0 or rng.random()<exp(-delta/t):
            current,current_cost=candidate,cost
        if current_cost<key(best):
            best=current
    return {"games":[[n for n in POOL if g&(1<<n)] for g in best],
            "objective":key(best),"initial_objective":initial_cost,
            "profile":profile,"weights":list(PROFILES[profile])}
