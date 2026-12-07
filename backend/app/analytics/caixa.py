"""Read-only adapter for the publicly reachable Caixa portal JSON endpoint.

The endpoint is not a documented/guaranteed public API. Keep XLSX import as fallback.
"""
import hashlib
import json
import re
import time
from datetime import date, datetime
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from app.analytics.history import DrawRecord
from app.analytics.probability import MODALITIES

BASE = "https://servicebus2.caixa.gov.br/portaldeloterias/api"
MAX_BYTES = 1_000_000


def endpoint(modality: str, contest: int | None = None) -> str:
    if modality not in MODALITIES:
        raise ValueError("Modalidade não suportada")
    if contest is not None and (type(contest) is not int or not 0 < contest <= 2_147_483_647):
        raise ValueError("Concurso inválido")
    url = f"{BASE}/{modality}"
    return f"{url}/{contest}" if contest is not None else url


def parse_response(raw: bytes, modality: str, contest: int | None = None) -> DrawRecord:
    url = endpoint(modality, contest)
    if len(raw) > MAX_BYTES:
        raise ValueError("Resposta excede limite")
    payload = json.loads(raw)
    if not isinstance(payload, dict):
        raise ValueError("Resposta não é objeto JSON")
    try:
        if payload["tipoJogo"].strip().upper() != modality.upper():
            raise ValueError("Modalidade divergente")
        number = payload["numero"]
        if type(number) is not int or not 0 < number <= 2_147_483_647:
            raise ValueError("Concurso inválido")
        if contest is not None and number != contest:
            raise ValueError("Concurso divergente")
        drawn = datetime.strptime(payload["dataApuracao"], "%d/%m/%Y").date()
        if drawn > date.today():
            raise ValueError("Data futura")
        raw_numbers = payload["listaDezenas"]
        if not isinstance(raw_numbers, list) or not all(
            isinstance(n, str) and re.fullmatch(r"[0-9]{1,2}", n) for n in raw_numbers
        ):
            raise ValueError("Formato das dezenas inválido")
        numbers = tuple(sorted(int(n) for n in raw_numbers))
        rules = MODALITIES[modality]
        if len(numbers) != rules.draw or len(set(numbers)) != rules.draw or not all(
            n in rules.number_range for n in numbers
        ):
            raise ValueError("Dezenas inválidas ou incompletas")
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValueError("Campos obrigatórios inválidos") from exc
    return DrawRecord(modality, number, drawn, numbers, url, hashlib.sha256(raw).hexdigest())


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("Redirecionamento recusado; verificar endpoint")


def fetch_raw(modality: str, contest: int | None = None) -> bytes:
    """Fetch and validate original JSON bytes from the fixed HTTPS origin."""
    url = endpoint(modality, contest)
    request = Request(url, headers={"Accept": "application/json", "User-Agent": "NexLoteria-Research/0.1"})
    opener = build_opener(NoRedirect())
    for attempt in range(3):
        try:
            with opener.open(request, timeout=15) as response:
                if response.headers.get_content_type() != "application/json":
                    raise ValueError("Resposta não é JSON")
                raw = response.read(MAX_BYTES + 1)
            parse_response(raw, modality, contest)
            return raw
        except HTTPError as exc:
            if exc.code not in (429, 502, 503, 504) or attempt == 2:
                raise
            # Stop on provider rate limiting rather than repeatedly requesting.
            if exc.code == 429:
                raise
        except (URLError, TimeoutError):
            if attempt == 2:
                raise
        time.sleep(2 ** attempt)
    raise RuntimeError("Falha de transporte")


def fetch(modality: str, contest: int | None = None) -> DrawRecord:
    return parse_response(fetch_raw(modality, contest), modality, contest)


def fetch_batch(modality: str, start: int, end: int, *, getter=fetch, pause=time.sleep) -> list[DrawRecord]:
    if not 0 < start <= end <= 2_147_483_647 or end - start >= 100:
        raise ValueError("Lote deve conter de 1 a 100 concursos")
    results = []
    for contest in range(start, end + 1):
        if results:
            pause(1.0)
        record = getter(modality, contest)
        if record.modality != modality or record.contest != contest:
            raise ValueError("Identidade de concurso divergente")
        if results and record.drawn_on < results[-1].drawn_on:
            raise ValueError("Datas fora de ordem")
        results.append(record)
    return results


def incremental_plan(last_stored: int, latest: int) -> tuple[int, int] | None:
    """Bound catch-up to one batch; never skip missing intervals."""
    if not 0 < last_stored <= latest <= 2_147_483_647:
        raise ValueError("Histórico local vazio ou concurso remoto anterior ao local")
    if last_stored == latest:
        return None
    return last_stored + 1, min(latest, last_stored + 100)
