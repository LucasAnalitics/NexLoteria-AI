"""Read-only Guto Alves results adapter; independent third-party origin."""

import hashlib
import json
from urllib.request import Request, build_opener

from app.analytics.caixa import MAX_BYTES, NoRedirect, endpoint as caixa_endpoint, parse_response
from app.analytics.history import DrawRecord

BASE = "https://loteriascaixa-api.herokuapp.com/api"


def endpoint(modality: str, contest: int | None = None) -> str:
    caixa_endpoint(modality, contest)  # Shared modality and contest bounds.
    return f"{BASE}/{modality}/{contest if contest is not None else 'latest'}"


def parse(raw: bytes, modality: str, contest: int | None = None) -> DrawRecord:
    url = endpoint(modality, contest)
    if len(raw) > MAX_BYTES:
        raise ValueError("Resposta excede limite")
    payload = json.loads(raw)
    if not isinstance(payload, dict):
        raise ValueError("Resposta não é objeto JSON")
    try:
        canonical = {
            "tipoJogo": payload["loteria"],
            "numero": payload["concurso"],
            "dataApuracao": payload["data"],
            "listaDezenas": payload["dezenas"],
        }
    except KeyError as exc:
        raise ValueError("Campos obrigatórios inválidos") from exc
    validated = parse_response(json.dumps(canonical).encode(), modality, contest)
    return DrawRecord(validated.modality, validated.contest, validated.drawn_on,
                      validated.numbers, url, hashlib.sha256(raw).hexdigest())


def fetch(modality: str, contest: int | None = None) -> DrawRecord:
    request = Request(endpoint(modality, contest), headers={
        "Accept": "application/json", "User-Agent": "NexLoteria-Research/0.1",
    })
    with build_opener(NoRedirect()).open(request, timeout=15) as response:
        if response.headers.get_content_type() != "application/json":
            raise ValueError("Resposta não é JSON")
        raw = response.read(MAX_BYTES + 1)
    return parse(raw, modality, contest)
