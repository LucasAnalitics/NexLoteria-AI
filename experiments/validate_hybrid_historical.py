"""Exploratory comparison on a supplied historical CSV; no training or selection."""
import argparse
import hashlib
import json
from pathlib import Path
from app.analytics.history import parse_history
from app.analytics.hybrid import PROFILES, hybrid_group
from app.analytics.optimization import research_group
from app.analytics.portfolio import SEEDS,_measure
from app.analytics.probability import MODALITIES


def evaluate(raw,source):
    records=sorted(parse_history(raw,source),key=lambda r:r.contest)
    if not 200<=len(records)<=10000 or any(r.modality!="lotofacil" for r in records) or [r.contest for r in records]!=list(range(1,len(records)+1)) or any(b.drawn_on<a.drawn_on for a,b in zip(records,records[1:])):
        raise ValueError("Histórico inválido")
    rows=records[len(records)*7//10:]
    draws=[set(r.numbers) for r in rows]
    methods={}
    for m in ("annealing",*PROFILES):
        groups=[(research_group(m,s) if m=="annealing" else hybrid_group(m,s))["games"] for s in SEEDS]
        metrics=_measure(draws,[[set(g) for g in p] for p in groups],MODALITIES["lotofacil"])
        metrics["portfolio_sha256"]=hashlib.sha256(json.dumps(groups,separators=(",",":")).encode()).hexdigest()
        methods[m]=metrics
    return {"protocol":"lotofacil-hybrid-retrospective-v1","source_url":source,"source_sha256":hashlib.sha256(raw).hexdigest(),"source_status":"declared_not_authenticated","count":len(records),"evaluated_count":len(rows),"first_test":rows[0].contest,"last_test":rows[-1].contest,"methods":methods,"note":"Estudo exploratório; período já examinado anteriormente. Não é validação confirmatória, previsão nem garantia."}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv",type=Path)
    p.add_argument("--source",required=True)
    args=p.parse_args()
    print(json.dumps(evaluate(args.csv.read_bytes(),args.source),ensure_ascii=False,indent=2))
