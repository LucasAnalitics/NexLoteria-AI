"""Operator-run research job, independent of HTTP request handling."""
import argparse
import json
from pathlib import Path

from sqlmodel import Session, col, select

from app.analytics.history import DrawRecord
from app.analytics.lab import MAX_RECORDS
from app.analytics.probability import MODALITIES
from app.analytics.research_report import research_report
from app.analytics.research_storage import store_report
from app.analytics.research_repository import save_report
from app.core.config import settings
from app.core.db import engine
from app.models import LotteryDraw


def run(modality: str, directory: Path) -> dict:
    if not settings.NEX_BETA_RESEARCH_ENABLED:
        raise RuntimeError("Research disabled")
    if modality not in MODALITIES:
        raise ValueError("Unsupported modality")
    with Session(engine) as session:
        rows = session.exec(
            select(LotteryDraw).where(LotteryDraw.modality == modality)
            .order_by(col(LotteryDraw.contest).asc()).limit(MAX_RECORDS + 1)
        ).all()
        records = [
            DrawRecord(r.modality, r.contest, r.drawn_on, tuple(r.numbers),
                       r.source_url, r.source_sha256)
            for r in rows
        ]
    report = research_report(records, modality)
    status = report["quality"]["status"]
    if status != "ready":
        return {"modality": modality, "status": status, "stored": False}
    with Session(engine) as session:
        save_report(session, report)
        session.commit()
    path = store_report(directory, report)
    return {"modality": modality, "status": status, "stored": True,
            "filename": path.name}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("modality", choices=sorted(MODALITIES))
    parser.add_argument("--directory", required=True, type=Path)
    args = parser.parse_args()
    result = run(args.modality, args.directory)
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["stored"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
