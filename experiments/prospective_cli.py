"""Offline prospective manifest and scoring. Does not place bets or publish hashes."""
import argparse
import json
from datetime import datetime,timezone
from pathlib import Path
from app.analytics.prospective import prepare,score

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="action",required=True)
    a=sub.add_parser("prepare")
    a.add_argument("latest_json",type=Path)
    b=sub.add_parser("score")
    b.add_argument("manifest",type=Path)
    b.add_argument("responses",type=Path)
    args=p.parse_args()
    if args.action=="prepare":
        result=prepare(args.latest_json.read_bytes(),datetime.now(timezone.utc))
    else:
        manifest=json.loads(args.manifest.read_text())
        payload=manifest["payload"]
        start,stop=payload["first_target"],payload["last_target"]
        if type(start) is not int or type(stop) is not int or stop-start!=49:
            raise ValueError("Janela inválida")
        result=score(manifest,{i:(args.responses/f"{i}.json").read_bytes() for i in range(start,stop+1)})
    print(json.dumps(result,ensure_ascii=False,indent=2))
