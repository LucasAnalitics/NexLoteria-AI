"""Offline aggregate research report; no betting recommendations."""
from app.analytics.calibration import calibrate
from app.analytics.history import DrawRecord
from app.analytics.lab import lab_report


def research_report(records: list[DrawRecord], modality: str) -> dict:
    """Apply existing quality gates before running the frozen calibration.

    Intended for a background worker or offline job, not a request handler.
    """
    quality = lab_report(records, modality)
    result = {
        "schema_version": 1,
        "modality": modality,
        "quality": quality,
        "calibration": None,
    }
    if quality["status"] != "ready":
        return result
    calibration = calibrate(records, modality)
    if calibration["canonical_data_sha256"] != quality["report"]["canonical_data_sha256"]:
        raise RuntimeError("Research snapshot mismatch")
    result["calibration"] = calibration
    return result
