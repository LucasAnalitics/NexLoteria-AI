"""Exact, fixed-seed replication across all eight research methods.

No optimization against draw data, adaptive seed selection or exclusions.
"""
import argparse
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from statistics import mean, median, pstdev
from pathlib import Path
from app.analytics.exact_coverage import all_masks, enumerate_group
from app.analytics.generator import generate
from app.analytics.hybrid import PROFILES, hybrid_group
from app.analytics.optimization import METHODS as OPT_METHODS,research_group
from app.analytics.portfolio import SEEDS, _measure
from app.analytics.probability import MODALITIES
from app.analytics.history import parse_history

METHODS=("uniform","diversity",*OPT_METHODS,*PROFILES)
REPLICATION_SEEDS=tuple(range(16001,16013))
assert not set(REPLICATION_SEEDS)&set(SEEDS)
_outcomes=None


def groups(method,seed):
    if method in ("uniform","diversity"):
        return generate("lotofacil",5,method,seed=seed)["games"]
    if method in PROFILES:
        return hybrid_group(method,seed)["games"]
    return research_group(method,seed)["games"]


def initialize():
    global _outcomes
    _outcomes=all_masks(25,15)


def evaluate(task):
    method,seed=task
    games=groups(method,seed)
    r=enumerate_group(_outcomes,games,population=25,draw_size=15,ticket_size=15,minimum=11)
    return method,seed,games,r


def summarize(values):
    if not values:
        raise ValueError("Amostra vazia")
    return {"mean":mean(values),"median":median(values),"min":min(values),"max":max(values),"population_stddev":pstdev(values)}


def compare(rows):
    """Rows in predeclared task order, exhaustive counts for every seed."""
    expected=[(m,s) for m in METHODS for s in REPLICATION_SEEDS]
    if [(m,s) for m,s,_,_ in rows]!=expected:
        raise ValueError("Protocolo incompleto ou fora da ordem")
    methods={}
    total=rows[0][3]["outcomes"]
    reference=[r["outcomes_with_any_award"]/total for m,s,g,r in rows if m=="uniform"]
    for method in METHODS:
        selected=[(s,g,r) for m,s,g,r in rows if m==method]
        rates=[r["outcomes_with_any_award"]/total for _,_,r in selected]
        delta=[a-b for a,b in zip(rates,reference)]
        methods[method]={
            "portfolio_sha256":hashlib.sha256(json.dumps([g for _,g,_ in selected],separators=(",",":")).encode()).hexdigest(),
            "coverage_summary":summarize(rates),
            "paired_difference_vs_uniform":summarize(delta),
            "seeds_above_uniform":sum(d>0 for d in delta),
            "seeds_below_uniform":sum(d<0 for d in delta),
            "seeds_equal_uniform":sum(d==0 for d in delta),
            "thresholds":[{"matches":k,"summary":summarize([r["at_least"][k-11]["outcomes_with_threshold"]/total for _,_,r in selected])} for k in range(11,16)],
            "ticket_award_events":sum(r["ticket_award_events"] for _,_,r in selected),
            "per_seed":[{"seed":s,"outcomes":r["outcomes"],"with_any_award":r["outcomes_with_any_award"],"thresholds":r["at_least"]} for s,_,r in selected],
        }
    return {"protocol":"lotofacil-fixed-seed-replication-v1","origin":"mathematical_enumeration_not_historical","seeds":list(REPLICATION_SEEDS),"groups_per_method":len(REPLICATION_SEEDS),"games_per_group":5,"outcomes_per_group":total,"group_outcome_observations":total*len(rows),"methods":methods,"note":"Dispersão descritiva entre grupos fixos, não intervalo de confiança nem prova de desempenho futuro. Nenhuma seleção automática. Todos os grupos incluídos."}


def build_report(workers=2):
    if type(workers) is not int or not 1<=workers<=4:
        raise ValueError("Use 1–4 processos")
    tasks=[(m,s) for m in METHODS for s in REPLICATION_SEEDS]
    if workers==1:
        initialize()
        rows=list(map(evaluate,tasks))
    else:
        with ProcessPoolExecutor(max_workers=workers,initializer=initialize) as pool:
            rows=list(pool.map(evaluate,tasks))
    return compare(rows)


def historical(raw,source):
    records=sorted(parse_history(raw,source),key=lambda r:r.contest)
    if not 200<=len(records)<=10000 or any(r.modality!="lotofacil" for r in records) or [r.contest for r in records]!=list(range(1,len(records)+1)) or any(b.drawn_on<a.drawn_on for a,b in zip(records,records[1:])):
        raise ValueError("Histórico inválido")
    selected=records[len(records)*7//10:]
    draws=[set(r.numbers) for r in selected]
    methods={}
    for method in METHODS:
        gs=[groups(method,s) for s in REPLICATION_SEEDS]
        result=_measure(draws,[[set(g) for g in p] for p in gs],MODALITIES["lotofacil"])
        result["portfolio_sha256"]=hashlib.sha256(json.dumps(gs,separators=(",",":")).encode()).hexdigest()
        methods[method]=result
    return {"protocol":"lotofacil-fixed-seed-replication-historical-v1","source_url":source,"source_sha256":hashlib.sha256(raw).hexdigest(),"source_status":"declared_not_authenticated","first_test":selected[0].contest,"last_test":selected[-1].contest,"draw_count":len(draws),"seeds":list(REPLICATION_SEEDS),"methods":methods,"note":"Período histórico já estudado; grupo de sementes inédito não torna o período um teste confirmatório independente."}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--workers",type=int,default=2)
    p.add_argument("--historical",type=Path)
    p.add_argument("--source")
    args=p.parse_args()
    if args.historical:
        if not args.source:
            p.error("--source é obrigatório com --historical")
        report=historical(args.historical.read_bytes(),args.source)
    else:
        report=build_report(args.workers)
    print(json.dumps(report,ensure_ascii=False,indent=2))
