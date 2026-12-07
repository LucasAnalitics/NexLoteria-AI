"""Offline research; input source remains explicit and unverified by this CLI."""
import argparse
import json
from hashlib import sha256
from pathlib import Path

from app.analytics.generator import generate
from app.analytics.history import parse_history
from app.analytics.optimization import METHODS, research_group
from app.analytics.portfolio import SEEDS, GAMES_PER_PORTFOLIO, _measure
from app.analytics.probability import MODALITIES


def evaluate(raw: bytes, source_url: str) -> dict:
    rows = sorted(parse_history(raw, source_url),key=lambda r:r.contest)
    if not 200 <= len(rows) <= 10000 or any(r.modality!="lotofacil" for r in rows) or [r.contest for r in rows]!=list(range(1,len(rows)+1)) or any(b.drawn_on<a.drawn_on for a,b in zip(rows,rows[1:])):
        raise ValueError("Exige histórico contínuo da Lotofácil, de 200 a 10.000 concursos")
    cut = len(rows)*7//10
    reserved = rows[cut:]
    draws = [set(r.numbers) for r in reserved]
    results = {}
    for method in ("uniform","diversity",*METHODS):
        groups = [generate("lotofacil",GAMES_PER_PORTFOLIO,method,seed=s)["games"] if method in ("uniform","diversity") else research_group(method,s)["games"] for s in SEEDS]
        report = _measure(draws,[[set(g) for g in p] for p in groups],MODALITIES["lotofacil"])
        report["portfolio_sha256"] = sha256(json.dumps(groups,separators=(",",":")).encode()).hexdigest()
        results[method]=report
    return {
        "protocol":"lotofacil-pairwise-overlap-research-v1","source_url":source_url,
        "source_sha256":sha256(raw).hexdigest(),"source_status":"declared_not_authenticated",
        "count":len(rows),"evaluated_count":len(reserved),"first_test":reserved[0].contest,"last_test":reserved[-1].contest,
        "seeds":list(SEEDS),"groups_per_method":len(SEEDS),"games_per_group":GAMES_PER_PORTFOLIO,"methods":results,
        "note":"Comparação retrospectiva exploratória. O período já foi examinado na etapa 11; não é confirmação independente. Nenhum método ajusta os jogos ao histórico. Não representa previsão ou retorno financeiro."
    }


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv",type=Path)
    parser.add_argument("--source",required=True)
    args=parser.parse_args()
    print(json.dumps(evaluate(args.csv.read_bytes(),args.source),ensure_ascii=False,indent=2))
