"""Operator-invoked synchronization. Dry run by default; no scheduled jobs activated."""
import argparse

from app.analytics.caixa import fetch, fetch_batch, incremental_plan
from app.analytics.import_history import persist_records
from app.analytics.probability import MODALITIES


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--modality", choices=MODALITIES, required=True)
    parser.add_argument("--start", type=int)
    parser.add_argument("--end", type=int)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--incremental", action="store_true", help="Recupera concursos seguintes ao maior concurso local")
    args = parser.parse_args()
    if (args.start is None) != (args.end is None):
        parser.error("--start e --end devem ser fornecidos juntos")
    if args.incremental and args.start is not None:
        parser.error("--incremental não pode ser combinado com intervalo explícito")
    if args.incremental:
        from sqlalchemy import func
        from sqlmodel import Session, select
        from app.core.db import engine
        from app.models import LotteryDraw

        with Session(engine) as session:
            last_stored = session.exec(select(func.max(LotteryDraw.contest)).where(LotteryDraw.modality == args.modality)).one()
        if last_stored is None:
            parser.error("Inicialize o histórico por arquivo oficial ou intervalo explícito")
        latest = fetch(args.modality)
        interval = incremental_plan(last_stored, latest.contest)
        if interval is None:
            print("Nenhum concurso posterior ao último armazenado")
            return
        records = fetch_batch(args.modality, *interval)
    elif args.start is None:
        records = [fetch(args.modality)]
    else:
        records = fetch_batch(args.modality, args.start, args.end)
    print(f"{len(records)} concursos validados: {records[0].contest}–{records[-1].contest}")
    if args.apply:
        print(f"{persist_records(records)} novos concursos gravados")
    else:
        print("Modo de validação: nenhuma gravação")


if __name__ == "__main__":
    main()
