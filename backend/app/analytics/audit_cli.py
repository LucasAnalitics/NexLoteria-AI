"""Run offline historical audit on validated canonical CSV."""
import argparse
import json
from pathlib import Path

from app.analytics.audit import audit
from app.analytics.history import parse_history
from app.analytics.probability import MODALITIES


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--source-url", required=True)
    parser.add_argument("--modality", choices=MODALITIES, required=True)
    parser.add_argument("--simulations", type=int, default=499)
    args = parser.parse_args()
    records = parse_history(args.csv.read_bytes(), args.source_url)
    print(json.dumps(audit(records, args.modality, args.simulations), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
