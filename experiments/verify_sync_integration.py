"""Integration verification: real Celery broker/Redis/PostgreSQL; no external provider.

Run only on an empty, migrated, disposable localhost database named nex_test
and isolated Redis database 15. Fixtures are not historical lottery results.
"""
import json
import os
from datetime import date
from queue import Queue
from urllib.error import HTTPError
from urllib.parse import urlsplit

from celery.contrib.testing.worker import start_worker
from celery.signals import task_postrun
import psycopg
from redis import Redis

from app.analytics.history import DrawRecord
from app.analytics.probability import MODALITIES
from app.sync.engine import run_cycle


def main():
    dsn = os.environ["NEX_SYNC_DATABASE_URL"]
    broker = os.environ["NEX_SYNC_REDIS_URL"]
    db_url, redis_url = urlsplit(dsn), urlsplit(broker)
    if (db_url.hostname != "127.0.0.1" or db_url.path != "/nex_test"
            or redis_url.hostname != "127.0.0.1" or redis_url.path != "/15"):
        raise ValueError("Use apenas serviços descartáveis locais")
    with psycopg.connect(dsn) as conn:
        for table in ("lottery_draw", "lottery_sync_status"):
            if conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0] != 0:
                raise ValueError("Banco descartável precisa estar vazio")
    with Redis.from_url(broker, decode_responses=True) as redis:
        if redis.dbsize() != 0:
            raise ValueError("Redis descartável precisa estar vazio")
        os.environ["NEX_SYNC_ENABLED"] = "1"
        os.environ["NEX_SYNC_REPAIR_HISTORY"] = "0"
        from app.sync import worker

        calls = []
        blocked = False

        def getter(modality, contest=None):
            calls.append(modality)
            if blocked:
                raise HTTPError("https://example.invalid/fixture", 429, "Fixture", {}, None)
            return DrawRecord(
                modality, contest or 1, date(2020, 1, 1),
                tuple(list(MODALITIES[modality].number_range)[:MODALITIES[modality].draw]),
                "https://example.invalid/fixture", "0" * 64,
            )

        def fixture_cycle(store, publish, *, repair):
            return run_cycle(store, publish, getter=getter, pause=lambda _: None, repair=repair)

        worker.run_cycle = fixture_cycle
        finished = Queue()

        def capture(task_id, task, retval, state, **kwargs):
            if task.name == "nex.sync.cycle":
                finished.put((task_id, state, retval))

        task_postrun.connect(capture, weak=False)

        def dispatch(expected):
            job = worker.sync_cycle.apply_async()
            task_id, state, result = finished.get(timeout=25)
            assert task_id == job.id and state == "SUCCESS", (task_id, state)
            assert result["state"] == expected, result

        try:
            with start_worker(worker.app, pool="solo", concurrency=1,
                              perform_ping_check=False, shutdown_timeout=25):
                dispatch("finished")
                assert calls == list(MODALITIES)
                with psycopg.connect(dsn) as conn:
                    assert conn.execute("SELECT count(*) FROM lottery_draw").fetchone()[0] == len(MODALITIES)
                    assert conn.execute("SELECT count(*) FROM lottery_sync_status WHERE state='ok'").fetchone()[0] == len(MODALITIES)
                for modality in MODALITIES:
                    assert json.loads(redis.hget("nex:sync:status:" + modality, "last_result"))["state"] == "ok"
                dispatch("finished")
                with psycopg.connect(dsn) as conn:
                    assert conn.execute("SELECT count(*) FROM lottery_draw").fetchone()[0] == len(MODALITIES)
                blocked = True
                before = len(calls)
                dispatch("provider_paused")
                assert len(calls) == before + 1
                assert redis.get("nex:sync:provider_pause") == "429"
                with psycopg.connect(dsn) as conn:
                    assert conn.execute(
                        "SELECT state, last_success IS NOT NULL FROM lottery_sync_status WHERE modality = 'lotofacil'"
                    ).fetchone() == ("provider_paused", True)
                dispatch("provider_paused")
                assert len(calls) == before + 1
        finally:
            task_postrun.disconnect(capture)
    print("OK: broker real, worker, persistência em seis modalidades, idempotência e pausa global; fonte simulada.")


if __name__ == "__main__":
    main()
