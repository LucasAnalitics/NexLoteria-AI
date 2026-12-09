"""Score one observed draw against the existing frozen research commitment."""
from app.analytics.caixa import parse_response
from app.analytics.prospective import PROTOCOL, WINDOW, _hash, fixed_groups


def score_draw(commitment: dict, contest: int, raw: bytes) -> dict:
    payload = commitment["payload"]
    if _hash(payload) != commitment["commitment_sha256"] or payload["protocol"] != PROTOCOL:
        raise ValueError("Compromisso inválido")
    start, stop = payload["first_target"], payload["last_target"]
    if (type(start) is not int or type(stop) is not int or start <= 0
            or stop - start + 1 != WINDOW
            or start != payload["latest_observed_contest"] + 1
            or type(contest) is not int or not start <= contest <= stop):
        raise ValueError("Concurso fora da janela experimental")
    groups = fixed_groups()
    if {method: _hash(group) for method, group in groups.items()} != payload["groups_sha256"]:
        raise ValueError("Grupos divergentes do compromisso")
    record = parse_response(raw, "lotofacil", contest)
    if record.drawn_on.isoformat() < payload["latest_observed_date"]:
        raise ValueError("Data incompatível")
    drawn = set(record.numbers)
    methods = {}
    for method, portfolios in groups.items():
        hits = [[len(drawn.intersection(game)) for game in portfolio]
                for portfolio in portfolios]
        methods[method] = {
            "hits": hits,
            "games": sum(len(group) for group in hits),
            "histogram": {str(k): sum(group.count(k) for group in hits)
                          for k in range(16)},
        }
    return {
        "protocol": PROTOCOL,
        "commitment_sha256": commitment["commitment_sha256"],
        "contest": contest,
        "source_sha256": record.source_sha256,
        "methods": methods,
        "timestamp_status": "local_unwitnessed",
        "note": "Resultado parcial descritivo; não comprova vantagem preditiva.",
    }
