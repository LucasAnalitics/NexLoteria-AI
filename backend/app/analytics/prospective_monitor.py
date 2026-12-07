"""Opt-in, bounded read-only collection for a frozen prospective study.

No strategy changes or interim scoring. Local archive hashes detect accidental
corruption, not independent timestamp or source authentication.
"""
import base64
import fcntl
import hashlib
import json
import os
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError

from app.analytics.caixa import endpoint, fetch_raw, parse_response, MAX_BYTES
from app.analytics.prospective import PROTOCOL, WINDOW, _hash, fixed_groups, score

BATCH = 5


def _validate_manifest(manifest):
    p=manifest["payload"]
    digest=manifest["commitment_sha256"]
    if _hash(p)!=digest or p["protocol"]!=PROTOCOL or p["modality"]!="lotofacil":
        raise ValueError("Manifesto inválido")
    start,stop=p["first_target"],p["last_target"]
    if type(start) is not int or type(stop) is not int or start<1 or stop>2_147_483_647 or stop-start+1!=WINDOW or start!=p["latest_observed_contest"]+1:
        raise ValueError("Janela inválida")
    if {m:_hash(g) for m,g in fixed_groups().items()}!=p["groups_sha256"]:
        raise ValueError("Conjuntos divergentes")
    return p,digest


def _atomic_json(path: Path, value):
    """Atomic replacement under the exclusive study lock."""
    fd,name=tempfile.mkstemp(prefix=".tmp-",dir=path.parent)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(value,f,ensure_ascii=False,indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(name,path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def _read_archive(path,contest):
    envelope=json.loads(path.read_text())
    raw=base64.b64decode(envelope["raw_base64"],validate=True)
    if len(raw)>MAX_BYTES or hashlib.sha256(raw).hexdigest()!=envelope["sha256"] or envelope["source_url"]!=endpoint("lotofacil",contest):
        raise ValueError("Arquivo coletado divergente")
    parse_response(raw,"lotofacil",contest)
    return raw


def collect(manifest, root: Path, *, getter=fetch_raw, pause=time.sleep):
    """One cycle, maximum five new published contests, one latest query."""
    p,digest=_validate_manifest(manifest)
    start,stop=p["first_target"],p["last_target"]
    directory=root/digest
    directory.mkdir(parents=True,exist_ok=True)
    with (directory/".lock").open("a") as lock:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            return {"state":"busy","commitment_sha256":digest}
        pause_path=directory/"provider-pause.json"
        responses={}
        previous_date=p["latest_observed_date"]
        for i in range(start,stop+1):
            path=directory/f"{i}.archive.json"
            if path.exists():
                raw=_read_archive(path,i)
                archived_date=parse_response(raw,"lotofacil",i).drawn_on.isoformat()
                if archived_date<previous_date:
                    raise ValueError("Datas do arquivo coletado fora de ordem")
                previous_date=archived_date
                responses[i]=raw
        def progress(state,**extra):
            result={"state":state,"commitment_sha256":digest,"first_target":start,
                    "last_target":stop,"collected":len(responses),"remaining":WINDOW-len(responses),
                    "timestamp_status":p["timestamp_status"],"interim_scores":False,
                    "checked_at":datetime.now(timezone.utc).isoformat(),**extra}
            _atomic_json(directory/"status.json",result)
            return result
        def finish():
            result=score(manifest,responses)
            result["note"] += " Coleta automática local; não certifica anterioridade independente."
            _atomic_json(directory/"final-report.json",result)
            return progress("complete")
        if len(responses)==WINDOW:
            return finish()
        if pause_path.exists():
            return progress("provider_paused",http_status=json.loads(pause_path.read_text())["http_status"])
        try:
            latest=parse_response(getter("lotofacil",None),"lotofacil")
            if latest.contest<p["latest_observed_contest"]:
                return progress("remote_stale",latest_official=latest.contest)
            targets=[i for i in range(start,min(stop,latest.contest)+1) if i not in responses][:BATCH]
            for i in targets:
                pause(1.0)
                raw=getter("lotofacil",i)
                current=parse_response(raw,"lotofacil",i)
                if current.drawn_on.isoformat()<p["latest_observed_date"]:
                    raise ValueError("Concurso anterior ao registro")
                records={j:parse_response(data,"lotofacil",j) for j,data in responses.items()}
                if any((j<i and r.drawn_on>current.drawn_on) or (j>i and r.drawn_on<current.drawn_on) for j,r in records.items()):
                    raise ValueError("Datas divergentes")
                _atomic_json(directory/f"{i}.archive.json",{
                    "source_url":endpoint("lotofacil",i),"sha256":current.source_sha256,
                    "raw_base64":base64.b64encode(raw).decode("ascii"),
                    "collected_at":datetime.now(timezone.utc).isoformat(),
                })
                responses[i]=raw
            if len(responses)==WINDOW:
                return finish()
            return progress("waiting" if not targets else "collected",latest_official=latest.contest)
        except HTTPError as exc:
            if exc.code in (401,403,429):
                _atomic_json(pause_path,{"http_status":exc.code})
                return progress("provider_paused",http_status=exc.code)
            return progress("provider_error",http_status=exc.code)
        except (URLError,TimeoutError):
            return progress("network_error")
        except (ValueError,KeyError,TypeError):
            return progress("invalid_response")
