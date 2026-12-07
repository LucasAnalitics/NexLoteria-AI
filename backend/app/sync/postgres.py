"""Minimal PostgreSQL storage for the independently deployed worker."""
from app.sync.engine import Snapshot


class PostgresStore:
    def __init__(self, dsn: str):
        self.dsn = dsn

    def snapshot(self, modality: str) -> Snapshot:
        import psycopg

        with psycopg.connect(self.dsn, connect_timeout=5) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """SELECT count(*), coalesce(max(contest), 0),
                       min(CASE WHEN contest > previous + 1 THEN previous + 1 END)
                       FROM (SELECT contest, lag(contest, 1, 0) OVER (ORDER BY contest) AS previous
                       FROM lottery_draw WHERE modality = %s) AS records""",
                    (modality,),
                )
                count, last, missing = cur.fetchone()
        return Snapshot(count, last, missing)

    def save(self, records) -> int:
        import psycopg
        from psycopg.types.json import Json

        if not records:
            return 0
        inserted = 0
        with psycopg.connect(self.dsn, connect_timeout=5) as conn:
            with conn.cursor() as cur:
                # Transaction-scoped lock serializes workers sharing this table
                # (manual imports are instead protected by the unique key).
                cur.execute("SELECT pg_advisory_xact_lock(691045891)")
                for r in records:
                    cur.execute(
                        """INSERT INTO lottery_draw
                           (modality, contest, drawn_on, numbers, source_url, source_sha256)
                           VALUES (%s,%s,%s,%s,%s,%s)
                           ON CONFLICT (modality, contest) DO NOTHING""",
                        (r.modality, r.contest, r.drawn_on, Json(list(r.numbers)),
                         r.source_url, r.source_sha256),
                    )
                    inserted += cur.rowcount
                    cur.execute(
                        "SELECT drawn_on, numbers FROM lottery_draw WHERE modality=%s AND contest=%s",
                        (r.modality, r.contest),
                    )
                    row = cur.fetchone()
                    if row is None or row[0] != r.drawn_on or row[1] != list(r.numbers):
                        raise ValueError("Concurso existente divergente; lote revertido")
                    cur.execute(
                        """SELECT EXISTS(SELECT 1 FROM lottery_draw
                           WHERE modality=%s AND ((contest < %s AND drawn_on > %s)
                           OR (contest > %s AND drawn_on < %s)))""",
                        (r.modality, r.contest, r.drawn_on, r.contest, r.drawn_on),
                    )
                    if cur.fetchone()[0]:
                        raise ValueError("Datas divergentes; lote revertido")
        return inserted

    def record_status(self, modality, result, timestamp) -> None:
        """Store sanitized observations and preserve the last successful query."""
        import psycopg

        state = result["state"]
        if state == "source_error" and result.get("http_status") in (401, 403, 429):
            state = "provider_paused"
        if state not in ("ok", "error", "source_error", "provider_paused"):
            raise ValueError("Estado de sincronização inválido")
        success = timestamp if state == "ok" else None
        remote = result["latest_remote"] if state == "ok" else None
        with psycopg.connect(self.dsn, connect_timeout=5) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """INSERT INTO lottery_sync_status
                       (modality, state, last_attempt, last_success, latest_remote)
                       VALUES (%s,%s,%s,%s,%s)
                       ON CONFLICT (modality) DO UPDATE SET
                       state = EXCLUDED.state, last_attempt = EXCLUDED.last_attempt,
                       last_success = COALESCE(EXCLUDED.last_success, lottery_sync_status.last_success),
                       latest_remote = COALESCE(EXCLUDED.latest_remote, lottery_sync_status.latest_remote)
                       WHERE EXCLUDED.last_attempt >= lottery_sync_status.last_attempt""",
                    (modality, state, timestamp, success, remote),
                )
