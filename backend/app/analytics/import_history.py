"""Explicit operator-only CSV import; no network requests or automatic writes."""
import argparse
from pathlib import Path

from app.analytics.history import DrawRecord, parse_history


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--source-url", required=True)
    parser.add_argument("--apply", action="store_true", help="Persist validated records")
    args = parser.parse_args()
    records = parse_history(args.csv.read_bytes(), args.source_url)
    if not args.apply:
        print(f"Validação concluída: {len(records)} concursos; nenhuma gravação")
        return
    print(f"Importação concluída: {persist_records(records)} novos concursos")


def persist_records(records: list[DrawRecord], *, dry_run: bool = False) -> int:
    """Check conflicts; optionally insert atomically without overwriting prior draws."""
    from sqlmodel import Session

    from app.core.db import engine
    from app.models import LotteryDraw

    inserted = 0
    with Session(engine) as session:
        for record in records:
            existing = session.get(LotteryDraw, (record.modality, record.contest))
            if existing is not None:
                if existing.drawn_on != record.drawn_on or existing.numbers != list(record.numbers):
                    raise ValueError(f"Conflito no concurso {record.modality}/{record.contest}; nenhuma alteração confirmada")
                continue
            if dry_run:
                continue
            session.add(LotteryDraw(modality=record.modality, contest=record.contest,
                                   drawn_on=record.drawn_on, numbers=list(record.numbers),
                                   source_url=record.source_url, source_sha256=record.source_sha256))
            inserted += 1
        if not dry_run:
            session.commit()
    return inserted


if __name__ == "__main__":
    main()
