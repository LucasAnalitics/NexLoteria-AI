from datetime import date
from urllib.error import HTTPError
import unittest

from app.analytics.history import DrawRecord
from app.analytics.probability import MODALITIES
from app.sync.engine import Snapshot, synchronize, run_cycle


def draw(modality, contest):
    rules = MODALITIES[modality]
    return DrawRecord(modality, contest, date(2020, 1, 1),
                      tuple(rules.number_range[:rules.draw]),
                      "https://servicebus2.caixa.gov.br/", "0" * 64)


class MemoryStore:
    def __init__(self, contests=()):
        self.rows = {("lotofacil", c): draw("lotofacil", c) for c in contests}
        self.writes = 0

    def snapshot(self, modality):
        ids = sorted(c for m, c in self.rows if m == modality)
        last = max(ids, default=0)
        missing = next((c for c in range(1, last + 1) if c not in ids), None)
        return Snapshot(len(ids), last, missing)

    def save(self, records):
        proposed = dict(self.rows)
        for r in records:
            key = (r.modality, r.contest)
            if key in proposed and proposed[key] != r:
                raise ValueError("conflict")
            proposed[key] = r
        inserted = len(proposed) - len(self.rows)
        self.rows = proposed
        self.writes += 1
        return inserted


def remote(latest):
    return lambda m, c=None: draw(m, c if c is not None else latest)


class SyncEngineTests(unittest.TestCase):
    def test_bootstrap_marks_missing(self):
        store = MemoryStore()
        result = synchronize("lotofacil", store, getter=remote(100), pause=lambda _: None)
        self.assertEqual(result["inserted"], 1)
        self.assertEqual(result["missing_before_latest_stored"], 99)

    def test_catch_up_bounded(self):
        store = MemoryStore(range(1, 11))
        result = synchronize("lotofacil", store, getter=remote(18), pause=lambda _: None)
        self.assertEqual(result["latest_stored"], 15)
        self.assertEqual(result["pending_new"], 3)
        result = synchronize("lotofacil", store, getter=remote(18), pause=lambda _: None)
        self.assertEqual(result["pending_new"], 0)
        self.assertEqual(result["count"], 18)

    def test_idempotent(self):
        store = MemoryStore(range(1, 11))
        for _ in range(2):
            result = synchronize("lotofacil", store, getter=remote(10), pause=lambda _: None)
            self.assertEqual(result["inserted"], 0)
        self.assertEqual(len(store.rows), 10)

    def test_no_silent_repair_by_default(self):
        store = MemoryStore([1, 3, 4, 5, 8])
        result = synchronize("lotofacil", store, getter=remote(8), pause=lambda _: None)
        self.assertEqual(result["missing_before_latest_stored"], 3)

    def test_opt_in_bounded_repair(self):
        store = MemoryStore([1, 3, 4, 5, 8])
        result = synchronize("lotofacil", store, getter=remote(8), repair=True, pause=lambda _: None)
        self.assertEqual(result["missing_before_latest_stored"], 1)
        result = synchronize("lotofacil", store, getter=remote(8), repair=True, pause=lambda _: None)
        self.assertEqual(result["missing_before_latest_stored"], 0)

    def test_invalid_identity_never_persists_partial_batch(self):
        store = MemoryStore([1])
        def bad(m, c=None):
            return draw(m, 99 if c == 3 else c or 4)
        with self.assertRaises(ValueError):
            synchronize("lotofacil", store, getter=bad, pause=lambda _: None)
        self.assertEqual(store.writes, 0)
        self.assertEqual(len(store.rows), 1)

    def test_remote_rollback_rejected(self):
        store = MemoryStore([1, 2, 3])
        with self.assertRaises(ValueError):
            synchronize("lotofacil", store, getter=remote(2), pause=lambda _: None)
        self.assertEqual(store.writes, 0)

    def test_http_429_stops_global_cycle(self):
        seen = []
        def restricted(m, c=None):
            seen.append(m)
            raise HTTPError("https://example.invalid", 429, "limit", {}, None)
        published = []
        result = run_cycle(MemoryStore(), lambda m, r: published.append((m, r)),
                           getter=restricted, pause=lambda _: None)
        self.assertEqual(len(seen), 1)
        self.assertEqual(result, {"state": "provider_paused", "http_status": 429})
        self.assertEqual(published[0][1]["state"], "source_error")

    def test_http_404_isolated(self):
        def getter(m, c=None):
            if m == "lotofacil":
                raise HTTPError("https://example.invalid", 404, "absent", {}, None)
            return draw(m, c or 1)
        published = {}
        result = run_cycle(MemoryStore(), lambda m, r: published.update({m: r}),
                           getter=getter, pause=lambda _: None)
        self.assertEqual(result["state"], "finished")
        self.assertEqual(published["lotofacil"]["http_status"], 404)
        self.assertEqual(len(published), len(MODALITIES))
        self.assertEqual(published["quina"]["state"], "ok")
