"""Daily batch entrypoint for an external scheduler with persistent storage."""
import argparse
import json
import logging
from pathlib import Path

from app.analytics.probability import MODALITIES
from app.analytics.research_job import run


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", required=True, type=Path)
    parser.add_argument("--modality", choices=sorted(MODALITIES),
                        action="append", required=True)
    args = parser.parse_args()
    failed = False
    for modality in dict.fromkeys(args.modality):
        try:
            result = run(modality, args.directory)
            print(json.dumps(result, ensure_ascii=False), flush=True)
            failed |= not result["stored"]
        except Exception:
            logging.error("Research job failed for %s", modality)
            failed = True
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
