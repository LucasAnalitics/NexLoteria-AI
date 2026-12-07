"""Celery worker. No scheduler or external calls unless explicitly activated."""
import json
import logging
import os
from datetime import datetime, timezone

from celery import Celery
from redis import Redis
from redis.exceptions import LockError

from app.sync.engine import run_cycle
from app.sync.postgres import PostgresStore

log = logging.getLogger(__name__)
BROKER = os.environ.get("NEX_SYNC_REDIS_URL", "redis://sync-redis:6379/0")
INTERVAL = int(os.environ.get("NEX_SYNC_INTERVAL_SECONDS", "1800"))
if not 300 <= INTERVAL <= 86400:
    raise ValueError("Intervalo permitido: 300–86400 segundos")

app = Celery("nexloteria_sync", broker=BROKER)
app.conf.update(
    task_serializer="json", accept_content=["json"], task_ignore_result=True,
    task_default_queue="nex-sync", worker_prefetch_multiplier=1,
    task_acks_late=False, task_time_limit=900, task_soft_time_limit=850,
    broker_connection_retry_on_startup=True,
    broker_transport_options={"visibility_timeout": 1200},
    timezone="UTC",
    beat_schedule={
        "caixa-cycle": {
            "task": "nex.sync.cycle", "schedule": float(INTERVAL),
            "options": {"expires": min(INTERVAL, 240), "queue": "nex-sync"},
        },
    },
)


@app.task(name="nex.sync.cycle")
def sync_cycle():
    if os.environ.get("NEX_SYNC_ENABLED") != "1":
        return {"state": "disabled"}
    redis = Redis.from_url(BROKER, socket_timeout=5, socket_connect_timeout=5, decode_responses=True)
    lock = redis.lock("nex:sync:lock", timeout=1200, blocking=False)
    if not lock.acquire(blocking=False):
        redis.close()
        return {"state": "busy"}
    try:
        if redis.exists("nex:sync:provider_pause"):
            return {"state": "provider_paused"}

        store = PostgresStore(os.environ["NEX_SYNC_DATABASE_URL"])

        def publish(modality, result):
            timestamp = datetime.now(timezone.utc)
            # Persist access restrictions before any additional status I/O.
            if result.get("http_status") in (401, 403, 429):
                redis.set("nex:sync:provider_pause", str(result["http_status"]))
            key = "nex:sync:status:" + modality
            values = {"last_attempt": timestamp.isoformat(), "last_result": json.dumps(result)}
            if result["state"] == "ok":
                values["last_success"] = timestamp.isoformat()
                values["last_success_result"] = json.dumps(result)
            redis.hset(key, mapping=values)
            store.record_status(modality, result, timestamp)
            log.info("sync %s %s", modality, json.dumps(result))

        result = run_cycle(
            store,
            publish,
            repair=os.environ.get("NEX_SYNC_REPAIR_HISTORY") == "1",
        )
        return result
    finally:
        try:
            lock.release()
        except LockError:
            log.warning("sync lease expired or ownership lost")
        redis.close()
