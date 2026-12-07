"""Real Redis + Celery PersistentScheduler; no provider requests."""
import os
from pathlib import Path
from queue import Empty, Queue
from tempfile import TemporaryDirectory
from time import monotonic, sleep
from urllib.parse import urlsplit

from celery.beat import PersistentScheduler
from celery.contrib.testing.worker import start_worker
from celery.signals import task_postrun
from redis import Redis


def main():
    url = os.environ["NEX_SYNC_REDIS_URL"]
    parsed = urlsplit(url)
    if parsed.hostname != "127.0.0.1" or parsed.path != "/15":
        raise ValueError("Use Redis local descartável no DB 15")
    os.environ["NEX_SYNC_ENABLED"] = "0"
    from app.sync import worker
    with Redis.from_url(url) as redis:
        if redis.dbsize() != 0:
            raise ValueError("Use Redis vazio")
    original = worker.app.conf.beat_schedule["caixa-cycle"]
    assert 300 <= original["schedule"] <= 86400
    # Accelerate only the in-process test clock, not the production configuration.
    worker.app.conf.beat_schedule = {
        "caixa-cycle": {**original, "schedule": 1.0},
    }
    finished = Queue()
    def capture(task, retval, state, **kwargs):
        if task.name == "nex.sync.cycle":
            finished.put((state, retval))
    task_postrun.connect(capture, weak=False)

    def await_tick(scheduler):
        deadline = monotonic() + 15
        while monotonic() < deadline:
            scheduler.tick()
            try:
                assert finished.get(timeout=0.1) == ("SUCCESS", {"state": "disabled"})
                return
            except Empty:
                pass
        raise TimeoutError("Nenhuma tarefa entregue pelo Beat")

    try:
        with TemporaryDirectory() as directory, start_worker(
            worker.app, pool="solo", concurrency=1, perform_ping_check=False, shutdown_timeout=20
        ):
            filename = str(Path(directory) / "beat")
            scheduler = PersistentScheduler(app=worker.app, schedule_filename=filename)
            try:
                await_tick(scheduler)
                first = scheduler.schedule["caixa-cycle"].total_run_count
                assert first >= 1
            finally:
                scheduler.close()
            scheduler = PersistentScheduler(app=worker.app, schedule_filename=filename)
            try:
                assert scheduler.schedule["caixa-cycle"].total_run_count == first
                await_tick(scheduler)
                assert scheduler.schedule["caixa-cycle"].total_run_count > first
            finally:
                scheduler.close()
    finally:
        task_postrun.disconnect(capture)
    print("OK: Beat entrega ao broker, worker desativado, agenda persistida e retomada após reabertura.")


if __name__ == "__main__":
    main()
