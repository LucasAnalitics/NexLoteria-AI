"""Bounded parallel exact enumeration of fixed Lotofácil research groups."""
import argparse
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from app.analytics.exact_coverage import all_masks, enumerate_group
from app.analytics.hybrid import PROFILES, hybrid_group
from app.analytics.optimization import research_group
from app.analytics.portfolio import SEEDS

METHODS=("annealing",*PROFILES)
_outcomes=None


def initialize():
    global _outcomes
    _outcomes=all_masks(25,15)


def evaluate(task):
    method,seed=task
    group=research_group(method,seed) if method=="annealing" else hybrid_group(method,seed)
    games=group["games"]
    result=enumerate_group(_outcomes,games,population=25,draw_size=15,ticket_size=15,minimum=11)
    return method,seed,games,result


def build_report(workers=2):
    if type(workers) is not int or not 1<=workers<=4:
        raise ValueError("Use 1 a 4 processos")
    tasks=[(m,s) for m in METHODS for s in SEEDS]
    if workers==1:
        initialize()
        rows=list(map(evaluate,tasks))
    else:
        with ProcessPoolExecutor(max_workers=workers,initializer=initialize) as pool:
            rows=list(pool.map(evaluate,tasks))
    methods={}
    for method in METHODS:
        selected=[(s,g,r) for m,s,g,r in rows if m==method]
        n=sum(r["outcomes"] for _,_,r in selected)
        methods[method]={
            "portfolio_sha256":hashlib.sha256(json.dumps([g for _,g,_ in selected],separators=(",",":")).encode()).hexdigest(),
            "observations":n,
            "ticket_award_events":sum(r["ticket_award_events"] for _,_,r in selected),
            "thresholds":[{"matches":k,"count":sum(r["at_least"][k-11]["outcomes_with_threshold"] for _,_,r in selected)} for k in range(11,16)],
            "per_group":[{"seed":s,"thresholds":r["at_least"]} for s,_,r in selected],
        }
    return {"protocol":"lotofacil-hybrid-exact-v1","origin":"mathematical_enumeration_not_historical","outcomes":rows[0][3]["outcomes"],"groups_per_method":len(SEEDS),"games_per_group":5,"seeds":list(SEEDS),"profiles":{k:list(v) for k,v in PROFILES.items()},"methods":methods,"note":"Cobertura exata dos grupos fixos sob sorteio uniforme. Não prevê dezenas, nem assegura premiação ou retorno. Não representa validação prospectiva. Perfis experimentais não disponibilizados no gerador."}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers",type=int,default=2)
    args=parser.parse_args()
    print(json.dumps(build_report(args.workers),ensure_ascii=False,indent=2))
