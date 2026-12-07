"""Run research-only calibration on a validated canonical CSV."""
import argparse
import json
from pathlib import Path

from app.analytics.calibration import calibrate
from app.analytics.history import parse_history
from app.analytics.probability import MODALITIES


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--source-url", required=True)
    parser.add_argument("--modality", choices=MODALITIES, required=True)
    args = parser.parse_args()
    try:
        if args.csv.stat().st_size > 20 * 1024 * 1024:
            raise ValueError("CSV excede 20 MiB")
        records = parse_history(args.csv.read_bytes(), args.source_url)
        result = calibrate(records, args.modality)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
