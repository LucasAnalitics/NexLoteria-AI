import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from app.analytics.calibration import PROTOCOL
from app.analytics.research_storage import report_path, store_report


class ResearchStorageTests(unittest.TestCase):
    def report(self):
        digest = "a" * 64
        return {
            "modality": "lotofacil",
            "quality": {"status": "ready", "report": {"canonical_data_sha256": digest}},
            "calibration": {"protocol": PROTOCOL, "modality": "lotofacil",
                            "canonical_data_sha256": digest},
        }

    def test_roundtrip(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            report = self.report()
            path = store_report(directory, report)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), report)
            self.assertEqual(list(directory.iterdir()), [path])

    def test_invalid_identity(self):
        with TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                report_path(Path(tmp), "../escape", "a" * 64)
            with self.assertRaises(ValueError):
                report_path(Path(tmp), "lotofacil", "../escape")

    def test_mismatch(self):
        with TemporaryDirectory() as tmp:
            report = self.report()
            report["calibration"]["canonical_data_sha256"] = "b" * 64
            with self.assertRaises(ValueError):
                store_report(Path(tmp), report)
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_incomplete(self):
        with TemporaryDirectory() as tmp:
            report = self.report()
            report["quality"]["status"] = "incomplete"
            with self.assertRaises(ValueError):
                store_report(Path(tmp), report)

    def test_failed_write_preserves_previous_report(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            report = self.report()
            path = store_report(directory, report)
            original = path.read_bytes()
            report["invalid"] = float("nan")
            with self.assertRaises(ValueError):
                store_report(directory, report)
            self.assertEqual(path.read_bytes(), original)
            self.assertEqual(list(directory.iterdir()), [path])


if __name__ == "__main__":
    unittest.main()
