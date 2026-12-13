from typing import Annotated, Literal

from pydantic import BaseModel, Field

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from starlette.concurrency import run_in_threadpool
from sqlalchemy import func
from sqlmodel import col, select

from app.analytics.probability import describe
from app.analytics.catalog import catalog
from app.api.deps import CurrentUser, SessionDep, get_current_active_superuser
from app.analytics.history import DrawRecord, parse_history
from app.analytics.import_history import review_records
from app.analytics.lab import MAX_RECORDS, lab_report
from app.models import LotteryDraw, LotterySyncStatus
from app.core.config import settings
from app.core.release import release_info

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/release")
def release(response: Response) -> dict:
    response.headers["Cache-Control"] = "no-store"
    return release_info()


@router.get("/modalities")
def modalities() -> dict:
    return {"data": catalog()}


@router.get("/probabilities/{modality}")
def probabilities(modality: Literal["lotofacil", "megasena", "quina", "lotomania", "timemania", "diadesorte"]) -> dict:
    """Theoretical probabilities for one simple ticket, not predictions."""
    return describe(modality)


@router.get("/history/{modality}")
def history(
    modality: Literal["lotofacil", "megasena", "quina", "lotomania", "timemania", "diadesorte"],
    session: SessionDep,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
) -> dict:
    """Read-only historical results, newest first; empty until verified import."""
    query = select(LotteryDraw).where(LotteryDraw.modality == modality)
    data = session.exec(query.order_by(col(LotteryDraw.contest).desc()).offset(offset).limit(limit)).all()
    count = session.exec(select(func.count()).select_from(LotteryDraw).where(LotteryDraw.modality == modality)).one()
    return {"data": data, "count": count, "offset": offset, "limit": limit}


@router.get("/laboratory/{modality}")
def laboratory(
    modality: Literal["lotofacil", "megasena", "quina", "lotomania", "timemania", "diadesorte"],
    session: SessionDep,
    current_user: CurrentUser,
) -> dict:
    """Bounded, authenticated, read-only evaluation on the stored history."""
    if not settings.NEX_BETA_RESEARCH_ENABLED:
        raise HTTPException(status_code=503, detail="Laboratório em manutenção")
    query = (
        select(LotteryDraw)
        .where(LotteryDraw.modality == modality)
        .order_by(col(LotteryDraw.contest).asc())
        .limit(MAX_RECORDS + 1)
    )
    rows = session.exec(query).all()
    records = [
        DrawRecord(r.modality, r.contest, r.drawn_on, tuple(r.numbers), r.source_url, r.source_sha256)
        for r in rows
    ]
    return lab_report(records, modality)


@router.get("/combinations/{modality}")
def combinations_endpoint(
    response: Response,
    modality: Literal["lotofacil", "megasena", "quina", "lotomania", "timemania", "diadesorte"],
    current_user: CurrentUser,
    strategy: Literal["uniform", "diversity"] = "uniform",
    count: Annotated[int, Query(ge=1, le=10)] = 1,
) -> dict:
    """Generate distinct combinations without performing or placing bets."""
    from app.analytics.generator import generate

    if not settings.NEX_BETA_GENERATOR_ENABLED:
        raise HTTPException(status_code=503, detail="Gerador em manutenção")
    response.headers["Cache-Control"] = "no-store"
    return generate(modality, count, strategy)

@router.get("/data-status/{modality}")
def data_status(
    response: Response,
    modality: Literal["lotofacil", "megasena", "quina", "lotomania", "timemania", "diadesorte"],
    session: SessionDep,
    current_user: CurrentUser,
) -> dict:
    """Read local database only; timestamps describe observations, not live draws."""
    response.headers["Cache-Control"] = "no-store"
    count, latest = session.exec(
        select(func.count(), func.max(LotteryDraw.contest))
        .select_from(LotteryDraw).where(LotteryDraw.modality == modality)
    ).one()
    observation = session.get(LotterySyncStatus, modality)
    return {
        "modality": modality,
        "count": count,
        "latest_stored": latest,
        "missing_before_latest_stored": (latest or 0) - count,
        "last_attempt_state": observation.state if observation else "not_observed",
        "last_attempt": observation.last_attempt if observation else None,
        "last_success": observation.last_success if observation else None,
        "latest_remote_observed": observation.latest_remote if observation else None,
        "freshness_guaranteed": False,
    }


@router.post("/history/convert-xlsx", dependencies=[Depends(get_current_active_superuser)])
async def convert_history_xlsx(
    request: Request,
    modality: Literal["lotofacil", "megasena", "quina", "lotomania", "timemania", "diadesorte"],
    source_url: Annotated[str, Query(max_length=2048)],
) -> dict:
    """Convert uploaded XLSX to canonical CSV without accessing the database."""
    from app.analytics.xlsx_history import MAX_UPLOAD_BYTES, convert_caixa

    if request.headers.get("content-type") not in (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "application/octet-stream",
    ):
        raise HTTPException(status_code=415, detail="Envie um arquivo XLSX")
    raw = bytearray()
    async for chunk in request.stream():
        if len(raw) + len(chunk) > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="Planilha excede 5 MB")
        raw.extend(chunk)
    try:
        csv = await run_in_threadpool(convert_caixa, bytes(raw), modality, source_url)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Planilha recusada: confira formato, cabeçalhos e concursos. Nenhuma gravação.") from exc
    except Exception as exc:
        # Malformed ZIP/XML/workbook metadata can raise several parser-specific errors.
        raise HTTPException(status_code=422, detail="Não foi possível ler a planilha XLSX. Nenhuma gravação.") from exc
    return {"csv": csv.decode("utf-8"), "dry_run": True}


class HistoryImportPayload(BaseModel):
    csv: str = Field(min_length=1, max_length=1_000_000)
    source_url: str = Field(max_length=2048)
    apply: bool = False


@router.post("/history/import", dependencies=[Depends(get_current_active_superuser)])
def import_history_endpoint(
    payload: HistoryImportPayload,
) -> dict:
    """Validate a CSV against stored draws and optionally persist it atomically."""
    try:
        records = parse_history(payload.csv.encode("utf-8"), payload.source_url)
        if len(records) > 500:
            raise ValueError("Limite de 500 concursos por lote")
        report = review_records(records, dry_run=not payload.apply)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"validated": len(records), **report, "dry_run": not payload.apply}

@router.get("/descriptive/{modality}")
def descriptive(
    modality: Literal["lotofacil", "megasena", "quina", "lotomania", "timemania", "diadesorte"],
    session: SessionDep,
    current_user: CurrentUser,
) -> dict:
    from app.analytics.descriptive import historical_summary

    rows = session.exec(
        select(LotteryDraw.contest, LotteryDraw.numbers)
        .where(LotteryDraw.modality == modality)
        .order_by(col(LotteryDraw.contest).desc())
        .limit(10000)
    ).all()
    ordered = list(reversed(rows))
    return historical_summary(modality, [row[1] for row in ordered], [row[0] for row in ordered])


class HistoryAuditPayload(BaseModel):
    csv: str = Field(min_length=1, max_length=1_000_000)
    source_url: str = Field(max_length=2048)


@router.post("/history/audit", dependencies=[Depends(get_current_active_superuser)])
def audit_history_endpoint(payload: HistoryAuditPayload, session: SessionDep) -> dict:
    """Compare uploaded reference with stored records; never modify data."""
    from app.analytics.integrity import compare_reference

    try:
        records = parse_history(payload.csv.encode("utf-8"), payload.source_url)
        if len(records) > 500:
            raise ValueError("Limite de 500 concursos por lote")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    stored = {}
    for modality in {record.modality for record in records}:
        contests = [record.contest for record in records if record.modality == modality]
        rows = session.exec(select(LotteryDraw).where(
            LotteryDraw.modality == modality, col(LotteryDraw.contest).in_(contests)
        )).all()
        stored.update({(row.modality, row.contest): row for row in rows})
    return compare_reference(records, stored)


@router.post("/history/official-check/{modality}", dependencies=[Depends(get_current_active_superuser)])
def official_check(
    modality: Literal["lotofacil", "megasena", "quina", "lotomania", "timemania", "diadesorte"],
    session: SessionDep,
    contest: Annotated[int | None, Query(ge=1, le=2147483647)] = None,
    provider: Literal["caixa", "third_party"] = "caixa",
) -> dict:
    """Compare one result from a fixed source, without writes or automatic failover."""
    from app.analytics import caixa, third_party
    from app.analytics.integrity import compare_reference
    from urllib.error import HTTPError, URLError

    source = "Caixa" if provider == "caixa" else "API de terceiros"
    getter = caixa.fetch if provider == "caixa" else third_party.fetch
    try:
        reference = getter(modality, contest)
    except HTTPError as exc:
        raise HTTPException(
            status_code=503, detail=f"Fonte {source} retornou HTTP {exc.code}; nenhuma gravação."
        ) from exc
    except TimeoutError as exc:
        raise HTTPException(status_code=503, detail=f"Tempo limite da consulta {source}; nenhuma gravação.") from exc
    except URLError as exc:
        reason = type(exc.reason).__name__
        # Do not expose arbitrary upstream messages, URLs or proxy configuration.
        category = reason if reason in {"TimeoutError", "SSLCertVerificationError", "gaierror", "ConnectionRefusedError", "ConnectionResetError"} else "erro de rede"
        raise HTTPException(status_code=503, detail=f"Falha de conexão com {source} ({category}); nenhuma gravação.") from exc
    except ValueError as exc:
        raise HTTPException(status_code=503, detail=f"Resposta {source} inválida: JSON, formato ou identidade do concurso; nenhuma gravação.") from exc
    existing = session.get(LotteryDraw, (modality, reference.contest))
    report = compare_reference([reference], {(modality, reference.contest): existing} if existing else {})
    latest_local = session.exec(select(func.max(LotteryDraw.contest)).where(
        LotteryDraw.modality == modality)).one()
    return {**report, "contest": reference.contest, "source_url": reference.source_url,
            "source_sha256": reference.source_sha256, "provider": provider,
            "drawn_on": reference.drawn_on.isoformat(),
            "latest_local": latest_local,
            "behind_local": contest is None and latest_local is not None and reference.contest < latest_local,
            "officially_verified": provider == "caixa" and report["matched"] == 1}


def _lotofacil_trial(rows: list[LotteryDraw]) -> dict:
    from collections import Counter
    from random import Random

    if len(rows) < 100:
        raise ValueError("Importe pelo menos 100 concursos consecutivos da Lotofácil.")
    for i, row in enumerate(rows):
        ns = row.numbers
        if (
            row.contest < 1 or len(ns) != 15
            or any(type(n) is not int or not 1 <= n <= 25 for n in ns)
            or len(set(ns)) != 15
            or (i and (row.contest != rows[i-1].contest + 1
                       or row.drawn_on < rows[i-1].drawn_on))
        ):
            raise ValueError("Verifique lacunas, datas e dezenas no histórico.")

    def portfolio(stop: int, weighted: bool) -> list[list[int]]:
        # Reproducible by target contest, including after the next import.
        rng = Random(f"lf-v1-{rows[stop-1].contest + 1}-{weighted}")
        counts = Counter(n for r in rows[stop-50:stop] for n in r.numbers)
        games: list[list[int]] = []
        for _ in range(100):
            # Exponential race samples without replacement. Add 12 hits
            # (20 uniform draws at 15/25) to smooth recent frequencies.
            def priority(n: int) -> float:
                return rng.expovariate(counts[n] + 12 if weighted else 1)

            game = sorted(sorted(range(1, 26), key=priority)[:15])
            if game not in games:
                games.append(game)
            if len(games) == 4:
                return games
        raise ValueError("Falha ao formar quatro jogos distintos.")

    def score(weighted: bool) -> list[int]:
        hits = Counter(
            len(set(game).intersection(rows[i].numbers))
            for i in range(len(rows)-50, len(rows))
            for game in portfolio(i, weighted)
        )
        return [hits[k] for k in range(11, 16)]

    return {
        "last": rows[-1].contest,
        "games": portfolio(len(rows), True),
        "frequency": score(True),
        "uniform": score(False),
    }


@router.get("/research/lotofacil/trial")
def lotofacil_trial(session: SessionDep, current_user: CurrentUser, response: Response) -> dict:
    if not (settings.NEX_BETA_RESEARCH_ENABLED and settings.NEX_BETA_GENERATOR_ENABLED):
        raise HTTPException(status_code=503, detail="Pesquisa ou gerador indisponível")
    response.headers["Cache-Control"] = "no-store"
    query = (
        select(LotteryDraw)
        .where(LotteryDraw.modality == "lotofacil")
        .order_by(col(LotteryDraw.contest).desc())
        .limit(100)
    )
    try:
        rows = list(reversed(session.exec(query).all()))
        report = _lotofacil_trial(rows)
        report["owner"] = str(current_user.id)
        report["draws"] = {str(r.contest): r.numbers for r in rows}
        return report
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
