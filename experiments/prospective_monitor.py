"""Opt-in local collection; one cycle or periodic loop. No real bets."""
import argparse
import json
import time
from pathlib import Path
from app.analytics.prospective_monitor import collect

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest",type=Path)
    p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--watch",action="store_true")
    p.add_argument("--interval",type=int,default=1800)
    args=p.parse_args()
    if not 300<=args.interval<=86400:
        p.error("Intervalo de 300 a 86400 segundos")
    manifest=json.loads(args.manifest.read_text())
    while True:
        report=collect(manifest,args.directory)
        print(json.dumps(report,ensure_ascii=False),flush=True)
        if not args.watch or report["state"] in ("complete","provider_paused","invalid_response","remote_stale"):
            break
        time.sleep(args.interval)
