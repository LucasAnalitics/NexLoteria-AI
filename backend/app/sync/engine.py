"""Bounded synchronization policy, independent of Celery and PostgreSQL."""
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
import time

from app.analytics.caixa import fetch
from app.analytics.history import DrawRecord
from app.analytics.probability import MODALITIES

BATCH_LIMIT = 5


@dataclass(frozen=True)
class Snapshot:
    count: int = 0
    last: int = 0
    first_missing: int | None = None


def synchronize(modality, store, *, getter=fetch, pause=time.sleep, repair=False):
    """Never skip forward gaps or overwrite an existing contest.

    Empty databases receive only the newest confirmed draw. History repair is
    separately opt-in and bounded. A complete history is never inferred from
    the latest draw alone.
    """
    if modality not in MODALITIES:
        raise ValueError("Modalidade inválida")
    before = store.snapshot(modality)
    latest = getter(modality)
    if latest.modality != modality or latest.contest < 1 or latest.contest < before.last:
        raise ValueError("Resultado remoto incompatível com histórico local")
    if before.last == 0:
        targets = [latest.contest]
    elif latest.contest > before.last:
        targets = list(range(before.last + 1, min(latest.contest, before.last + BATCH_LIMIT) + 1))
    elif repair and before.first_missing is not None:
        # Re-query at most five slots, including any already stored; conflicts
        # will be caught by the atomic store. No bulk scraping.
        targets = list(range(before.first_missing, min(before.last, before.first_missing + BATCH_LIMIT - 1) + 1))
    else:
        targets = [latest.contest]  # Revalidate the stored latest as well.
    records = []
    for contest in targets:
        if contest == latest.contest:
            record = latest
        else:
            pause(1.0)
            record = getter(modality, contest)
        if record.modality != modality or record.contest != contest:
            raise ValueError("Identidade de concurso divergente")
        if records and record.drawn_on < records[-1].drawn_on:
            raise ValueError("Datas fora de ordem")
        records.append(record)
    inserted = store.save(records)
    after = store.snapshot(modality)
    return {
        "state": "ok",
        "inserted": inserted,
        "latest_remote": latest.contest,
        "latest_stored": after.last,
        "count": after.count,
        "missing_before_latest_stored": after.last - after.count,
        "pending_new": max(0, latest.contest - after.last),
    }


def run_cycle(store, publish, *, getter=fetch, pause=time.sleep, repair=False):
    """Run each modality sequentially, stopping globally on access restrictions."""
    for index, modality in enumerate(MODALITIES):
        if index:
            pause(2.0)
        try:
            result = synchronize(modality, store, getter=getter, pause=pause, repair=repair)
        except HTTPError as exc:
            result = {"state": "source_error", "http_status": exc.code}
            publish(modality, result)
            if exc.code in (401, 403, 429):
                return {"state": "provider_paused", "http_status": exc.code}
            continue
        except (ValueError, URLError, TimeoutError):
            result = {"state": "error"}
        except Exception:
            # Stop on unexpected storage/runtime failures without leaking credentials.
            publish(modality, {"state": "error"})
            return {"state": "aborted"}
        publish(modality, result)
    return {"state": "finished"}
