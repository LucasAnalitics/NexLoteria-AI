"""Enumerate every Lotofácil outcome for the exact portfolios of stage 12."""
import argparse
import hashlib
import json
from app.analytics.exact_coverage import all_masks, enumerate_group
from app.analytics.generator import generate
from app.analytics.optimization import METHODS, research_group
from app.analytics.portfolio import SEEDS, GAMES_PER_PORTFOLIO


def build_report():
    outcomes=all_masks(25,15)
    reports={}
    for method in ("uniform","diversity",*METHODS):
        groups=[generate("lotofacil",GAMES_PER_PORTFOLIO,method,seed=s)["games"] if method in ("uniform","diversity") else research_group(method,s)["games"] for s in SEEDS]
        per_group=[enumerate_group(outcomes,p,population=25,draw_size=15,ticket_size=15,minimum=11) for p in groups]
        n=len(outcomes)*len(groups)
        total=sum(g["outcomes_with_any_award"] for g in per_group)
        reports[method]={
            "portfolio_sha256":hashlib.sha256(json.dumps(groups,separators=(",",":")).encode()).hexdigest(),
            "group_outcome_observations":n,
            "with_any_award":total,
            "without_award":n-total,
            "any_award_fraction":total/n,
            "ticket_award_events":sum(g["ticket_award_events"] for g in per_group),
            "tiers":[{"matches":k,"group_outcomes_with_tier":sum(g["tiers"][k-11]["outcomes_with_tier"] for g in per_group)} for k in range(11,16)],
            "per_group":per_group,
        }
    return {"protocol":"exact-enumeration-lotofacil-v1","origin":"mathematical_enumeration_not_historical","outcomes":len(outcomes),"groups_per_method":len(SEEDS),"games_per_group":GAMES_PER_PORTFOLIO,"seeds":list(SEEDS),"methods":reports,"note":"Cobertura exata condicional aos grupos fixos e sorteio uniforme, não previsão. Faixas podem se sobrepor; não somar como se fossem independentes."}


if __name__=="__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    print(json.dumps(build_report(),ensure_ascii=False,indent=2))
