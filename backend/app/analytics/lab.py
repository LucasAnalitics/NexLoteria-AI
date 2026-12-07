"""Quality gates for the read-only comparative dashboard."""
import re
from datetime import date
from urllib.parse import urlparse

from app.analytics.benchmark import benchmark
from app.analytics.history import DrawRecord
from app.analytics.probability import MODALITIES
from app.analytics.portfolio import portfolio_report

MIN_RECORDS = 200
MAX_RECORDS = 10000
CAIXA_HOSTS = {"caixa.gov.br", "www.caixa.gov.br", "loterias.caixa.gov.br", "servicebus2.caixa.gov.br"}


def declared_caixa(record: DrawRecord) -> bool:
    try:
        source = urlparse(record.source_url)
        return (
            source.scheme == "https"
            and source.hostname in CAIXA_HOSTS
            and source.port in (None, 443)
            and source.username is None and source.password is None
            and bool(re.fullmatch(r"[0-9a-f]{64}", record.source_sha256))
        )
    except ValueError:
        return False


def lab_report(records: list[DrawRecord], modality: str) -> dict:
    """Return only quality metadata and aggregate holdout results.

    Source metadata is declared by the importer; it is not a proof of authenticity.
    A complete-from-one sequence is not necessarily up to date.
    """
    rules = MODALITIES[modality]
    rows = sorted((r for r in records if r.modality == modality), key=lambda r: r.contest)
    result = {
        "modality": modality,
        "count": len(rows),
        "minimum": MIN_RECORDS,
        "maximum": MAX_RECORDS,
        "first_contest": rows[0].contest if rows else None,
        "last_contest": rows[-1].contest if rows else None,
        "latest_stored_date": rows[-1].drawn_on.isoformat() if rows else None,
        "missing_before_last": None,
        "source": "declared_caixa" if rows and all(map(declared_caixa, rows)) else "unverified",
        "status": "empty",
        "report": None,
    }
    if not rows:
        return result
    if len(rows) > MAX_RECORDS:
        result["status"] = "limit"
        return result
    if any(
        r.contest <= 0
        or r.drawn_on > date.today()
        or len(r.numbers) != rules.draw
        or len(set(r.numbers)) != rules.draw
        or any(type(n) is not int or n not in rules.number_range for n in r.numbers)
        for r in rows
    ) or any(b.contest <= a.contest or b.drawn_on < a.drawn_on for a, b in zip(rows, rows[1:])):
        result["status"] = "invalid"
        return result
    result["missing_before_last"] = rows[-1].contest - len(rows)
    if result["source"] != "declared_caixa":
        result["status"] = "unverified_source"
    elif result["missing_before_last"]:
        result["status"] = "incomplete"
    elif len(rows) < MIN_RECORDS:
        result["status"] = "insufficient"
    else:
        result["status"] = "ready"
        result["report"] = benchmark(rows, modality)
        cut = result["report"]["train"]["count"]
        result["report"]["portfolio_comparison"] = portfolio_report(rows[cut:], modality)
    return result
