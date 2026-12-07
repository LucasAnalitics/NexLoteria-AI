"""Run bounded, reproducible virtual draws; output JSON to stdout."""
import argparse
import json

from app.analytics.monte_carlo import DEFAULT_DRAWS, simulate
from app.analytics.probability import MODALITIES

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--draws", type=int, default=DEFAULT_DRAWS)
    parser.add_argument("--modality", choices=[*MODALITIES, "all"], default="all")
    args = parser.parse_args()
    modes = MODALITIES if args.modality == "all" else [args.modality]
    print(json.dumps({m: simulate(m, args.draws) for m in modes}, ensure_ascii=False, indent=2, allow_nan=False))
