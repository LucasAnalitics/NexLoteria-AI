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


def review_records(records: list[DrawRecord], *, dry_run: bool = True) -> dict[str, int]:
    """Compare a validated batch first, then insert missing draws only if requested."""
    from sqlmodel import Session, col, select

    from app.core.db import engine
    from app.models import LotteryDraw

    contests_by_modality: dict[str, list[int]] = {}
    for record in records:
        contests_by_modality.setdefault(record.modality, []).append(record.contest)

    with Session(engine) as session:
        stored = {}
        for modality, contests in contests_by_modality.items():
            for start in range(0, len(contests), 500):
                rows = session.exec(select(LotteryDraw).where(
                    LotteryDraw.modality == modality,
                    col(LotteryDraw.contest).in_(contests[start:start + 500]),
                )).all()
                stored.update({(row.modality, row.contest): row for row in rows})

        missing = []
        for record in records:
            existing = stored.get((record.modality, record.contest))
            if existing is None:
                missing.append(record)
            elif existing.drawn_on != record.drawn_on or existing.numbers != list(record.numbers):
                raise ValueError(f"Conflito no concurso {record.modality}/{record.contest}; nenhuma alteração confirmada")

        if not dry_run:
            for record in missing:
                session.add(LotteryDraw(modality=record.modality, contest=record.contest,
                                       drawn_on=record.drawn_on, numbers=list(record.numbers),
                                       source_url=record.source_url, source_sha256=record.source_sha256))
            session.commit()
        return {"matched": len(records) - len(missing), "missing": len(missing),
                "inserted": 0 if dry_run else len(missing)}


def persist_records(records: list[DrawRecord], *, dry_run: bool = False) -> int:
    """Preserve the CLI import contract; no overwrites."""
    return review_records(records, dry_run=dry_run)["inserted"]


if __name__ == "__main__":
    main()
