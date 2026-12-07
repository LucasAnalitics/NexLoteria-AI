"""Run the frozen holdout benchmark on a validated historical CSV."""
import argparse
import json
from pathlib import Path

from app.analytics.benchmark import benchmark
from app.analytics.history import parse_history
from app.analytics.probability import MODALITIES


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--source-url", required=True)
    parser.add_argument("--modality", choices=MODALITIES, required=True)
    args = parser.parse_args()
    try:
        if args.csv.stat().st_size > 20 * 1024 * 1024:
            raise ValueError("CSV excede 20 MiB")
        records = parse_history(args.csv.read_bytes(), args.source_url)
        report = benchmark(records, args.modality)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
