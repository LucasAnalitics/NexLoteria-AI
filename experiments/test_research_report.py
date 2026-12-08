import unittest
from unittest.mock import patch

from app.analytics.research_report import research_report


class ResearchReportTests(unittest.TestCase):
    @patch("app.analytics.research_report.calibrate")
    @patch("app.analytics.research_report.lab_report")
    def test_quality_gate(self, lab, calibrate):
        for status in ("empty", "invalid", "incomplete", "insufficient", "limit", "unverified_source"):
            with self.subTest(status=status):
                lab.return_value = {"status": status, "report": None}
                result = research_report([], "lotofacil")
                self.assertIsNone(result["calibration"])
                self.assertEqual(result["quality"]["status"], status)
        calibrate.assert_not_called()

    @patch("app.analytics.research_report.calibrate")
    @patch("app.analytics.research_report.lab_report")
    def test_matching_snapshot(self, lab, calibrate):
        lab.return_value = {"status": "ready", "report": {"canonical_data_sha256": "a"}}
        calibrate.return_value = {"canonical_data_sha256": "a"}
        records = []
        result = research_report(records, "lotofacil")
        calibrate.assert_called_once_with(records, "lotofacil")
        self.assertEqual(result["calibration"], calibrate.return_value)
        self.assertEqual(result["schema_version"], 1)

    @patch("app.analytics.research_report.calibrate")
    @patch("app.analytics.research_report.lab_report")
    def test_snapshot_mismatch(self, lab, calibrate):
        lab.return_value = {"status": "ready", "report": {"canonical_data_sha256": "a"}}
        calibrate.return_value = {"canonical_data_sha256": "b"}
        with self.assertRaises(RuntimeError):
            research_report([], "lotofacil")


if __name__ == "__main__":
    unittest.main()
