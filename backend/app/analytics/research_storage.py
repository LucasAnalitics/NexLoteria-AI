"""Offline report persistence; directory must be private and operator-controlled."""
import json
import os
import re
from pathlib import Path
from tempfile import NamedTemporaryFile

from app.analytics.calibration import PROTOCOL
from app.analytics.probability import MODALITIES


def report_path(directory: Path, modality: str, digest: str) -> Path:
    if modality not in MODALITIES or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError("Invalid report identity")
    return directory / f"{modality}-{PROTOCOL}-{digest}.json"


def store_report(directory: Path, report: dict) -> Path:
    calibration = report.get("calibration")
    if report["quality"]["status"] != "ready" or not calibration:
        raise ValueError("Only completed research reports may be stored")
    digest = calibration["canonical_data_sha256"]
    modality = report["modality"]
    if (calibration["protocol"] != PROTOCOL
            or calibration["modality"] != modality
            or report["quality"]["report"]["canonical_data_sha256"] != digest):
        raise ValueError("Report identity mismatch")
    path = report_path(directory, modality, digest)
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    temporary = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=directory,
                                delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(report, stream, ensure_ascii=False, allow_nan=False)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return path
