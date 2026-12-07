"""Local prospective research commitments; a hash is not a trusted timestamp."""
import hashlib
import json
from datetime import datetime, timezone

from app.analytics.generator import generate
from app.analytics.optimization import METHODS, research_group
from app.analytics.portfolio import SEEDS, GAMES_PER_PORTFOLIO, _measure
from app.analytics.probability import MODALITIES
from app.analytics.caixa import parse_response

PROTOCOL = "lotofacil-prospective-fixed-groups-v1"
WINDOW = 50


def _hash(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()


def fixed_groups():
    return {method:[generate("lotofacil",GAMES_PER_PORTFOLIO,method,seed=s)["games"] if method in ("uniform","diversity") else research_group(method,s)["games"] for s in SEEDS] for method in ("uniform","diversity",*METHODS)}


def prepare(latest_raw: bytes, now: datetime) -> dict:
    latest = parse_response(latest_raw,"lotofacil")
    if now.tzinfo is None or now.utcoffset() is None or latest.drawn_on>now.date():
        raise ValueError("Data de registro inválida")
    groups=fixed_groups()
    payload={
        "protocol":PROTOCOL,"modality":"lotofacil",
        "local_created_at":now.astimezone(timezone.utc).isoformat(),
        "latest_observed_contest":latest.contest,
        "latest_observed_date":latest.drawn_on.isoformat(),
        "latest_response_sha256":hashlib.sha256(latest_raw).hexdigest(),
        "first_target":latest.contest+1,"last_target":latest.contest+WINDOW,
        "groups_sha256":{method:_hash(p) for method,p in groups.items()},
        "seeds":list(SEEDS),"groups_per_method":len(SEEDS),"games_per_group":GAMES_PER_PORTFOLIO,
        "timestamp_status":"local_unwitnessed",
    }
    return {"payload":payload,"commitment_sha256":_hash(payload)}


def score(commitment: dict, responses: dict[int,bytes]) -> dict:
    payload=commitment["payload"]
    if _hash(payload)!=commitment["commitment_sha256"] or payload["protocol"]!=PROTOCOL:
        raise ValueError("Compromisso inválido")
    start=payload["first_target"]
    stop=payload["last_target"]
    if type(start) is not int or type(stop) is not int or start<=0 or stop-start+1!=WINDOW or start!=payload["latest_observed_contest"]+1:
        raise ValueError("Janela inválida")
    if set(responses)!=set(range(start,stop+1)):
        raise ValueError("A janela futura deve estar completa")
    groups=fixed_groups()
    if {method:_hash(p) for method,p in groups.items()}!=payload["groups_sha256"]:
        raise ValueError("Grupos divergentes do compromisso")
    records=[parse_response(responses[i],"lotofacil",i) for i in range(start,stop+1)]
    if any(b.drawn_on<a.drawn_on for a,b in zip(records,records[1:])) or records[0].drawn_on.isoformat()<payload["latest_observed_date"]:
        raise ValueError("Datas incompatíveis")
    draws=[set(r.numbers) for r in records]
    return {
        "protocol":PROTOCOL,"commitment_sha256":commitment["commitment_sha256"],
        "first_target":start,"last_target":stop,"draw_count":len(draws),
        "source_status":"local_json_with_declared_caixa_origin",
        "source_sha256":{str(i):hashlib.sha256(responses[i]).hexdigest() for i in range(start,stop+1)},
        "methods":{m:_measure(draws,[[set(g) for g in p] for p in groups[m]],MODALITIES["lotofacil"]) for m in groups},
        "note":"Sem prova independente da data de registro ou autenticidade dos arquivos locais. Sem apostas, sem ajuste retrospectivo, sem previsão."
    }
