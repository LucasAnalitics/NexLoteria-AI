import base64
import hashlib
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError
from app.analytics.prospective import prepare
from app.analytics.prospective_monitor import collect
from test_prospective import draw


class MonitorTests(unittest.TestCase):
    def setUp(self):
        self.manifest=prepare(draw(100),datetime(2020,1,1,tzinfo=timezone.utc))
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.calls=[]
    def getter(self,latest):
        def get(modality,contest):
            self.calls.append(contest)
            return draw(latest if contest is None else contest)
        return get
    def cycle(self,getter):
        return collect(self.manifest,self.root,getter=getter,pause=lambda _:None)
    def test_wait_no_future_queries(self):
        r=self.cycle(self.getter(100))
        self.assertEqual(r["state"],"waiting")
        self.assertEqual(self.calls,[None])
        self.assertFalse(r["interim_scores"])
    def test_bounded_incremental_idempotent(self):
        self.assertEqual(self.cycle(self.getter(150))["collected"],5)
        self.assertEqual(self.calls,[None,101,102,103,104,105])
        self.calls.clear()
        self.assertEqual(self.cycle(self.getter(150))["collected"],10)
        self.assertEqual(self.calls,[None,106,107,108,109,110])
    def test_complete_only_after_window(self):
        for _ in range(10):
            r=self.cycle(self.getter(150))
        self.assertEqual(r["state"],"complete")
        report=json.loads((self.root/self.manifest["commitment_sha256"]/"final-report.json").read_text())
        self.assertEqual(report["draw_count"],50)
        self.calls.clear()
        self.assertEqual(self.cycle(self.getter(150))["state"],"complete")
        self.assertEqual(self.calls,[])
    def test_persistent_provider_pause(self):
        def blocked(*args):
            raise HTTPError("https://example.invalid",429,"blocked",{},None)
        self.assertEqual(self.cycle(blocked)["state"],"provider_paused")
        self.assertEqual(self.cycle(self.getter(150))["state"],"provider_paused")
        self.assertEqual(self.calls,[])
    def test_corrupt_archive_fails_closed(self):
        self.cycle(self.getter(101))
        path=self.root/self.manifest["commitment_sha256"]/"101.archive.json"
        doc=json.loads(path.read_text());doc["sha256"]="0"*64
        path.write_text(json.dumps(doc))
        with self.assertRaises(ValueError):
            self.cycle(self.getter(102))
    def test_never_accept_wrong_contest(self):
        r=self.cycle(lambda m,c:draw(101 if c is None else 102))
        self.assertEqual(r["state"],"invalid_response")
        self.assertEqual(r["collected"],0)
    def test_stale(self):
        self.assertEqual(self.cycle(self.getter(99))["state"],"remote_stale")

    def test_archive_dates_validated_before_network(self):
        self.cycle(self.getter(102))
        folder=self.root/self.manifest["commitment_sha256"]
        path=folder/"101.archive.json"
        doc=json.loads(path.read_text())
        raw=json.loads(base64.b64decode(doc["raw_base64"]))
        raw["dataApuracao"]="02/01/2020"
        changed=json.dumps(raw).encode()
        doc["raw_base64"]=base64.b64encode(changed).decode("ascii")
        doc["sha256"]=hashlib.sha256(changed).hexdigest()
        path.write_text(json.dumps(doc))
        self.calls.clear()
        with self.assertRaisesRegex(ValueError,"fora de ordem"):
            self.cycle(self.getter(103))
        self.assertEqual(self.calls,[])
        self.assertFalse((folder/"103.archive.json").exists())

    def test_archive_older_than_manifest_rejected(self):
        self.cycle(self.getter(101))
        path=self.root/self.manifest["commitment_sha256"]/"101.archive.json"
        doc=json.loads(path.read_text())
        raw=json.loads(base64.b64decode(doc["raw_base64"]))
        raw["dataApuracao"]="31/12/2019"
        changed=json.dumps(raw).encode()
        doc["raw_base64"]=base64.b64encode(changed).decode("ascii")
        doc["sha256"]=hashlib.sha256(changed).hexdigest()
        path.write_text(json.dumps(doc))
        self.calls.clear()
        with self.assertRaisesRegex(ValueError,"fora de ordem"):
            self.cycle(self.getter(102))
        self.assertEqual(self.calls,[])
