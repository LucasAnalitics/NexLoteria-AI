"""Persistent research snapshots. Schema must be installed by migration."""
import json
import re

from sqlalchemy import text
from sqlmodel import Session

from app.analytics.calibration import PROTOCOL
from app.analytics.probability import MODALITIES


def save_report(session: Session, report: dict) -> None:
    calibration = report.get("calibration") or {}
    modality = report["modality"]
    digest = calibration.get("canonical_data_sha256", "")
    if (report["quality"]["status"] != "ready"
            or modality not in MODALITIES
            or not re.fullmatch(r"[0-9a-f]{64}", digest)
            or calibration.get("protocol") != PROTOCOL
            or calibration.get("modality") != modality
            or report["quality"]["report"]["canonical_data_sha256"] != digest):
        raise ValueError("Invalid research report identity")
    session.execute(text("""
        INSERT INTO lottery_research_report (modality, protocol, digest, payload)
        VALUES (:modality, :protocol, :digest, CAST(:payload AS jsonb))
        ON CONFLICT (modality, protocol, digest) DO NOTHING
    """), {"modality": modality, "protocol": PROTOCOL, "digest": digest,
           "payload": json.dumps(report, ensure_ascii=False, allow_nan=False)})


def load_report(session: Session, modality: str, digest: str) -> dict | None:
    if modality not in MODALITIES or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError("Invalid research report identity")
    return session.execute(text("""
        SELECT payload FROM lottery_research_report
        WHERE modality = :modality AND protocol = :protocol AND digest = :digest
    """), {"modality": modality, "protocol": PROTOCOL, "digest": digest}).scalar_one_or_none()
