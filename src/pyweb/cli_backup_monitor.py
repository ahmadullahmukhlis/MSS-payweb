"""Private local recovery event history and backup freshness monitoring."""
import json
import math
import os
import secrets
import stat
import sys
import time
from pathlib import Path
from .cli_backup_bundle import _private_directory

def record_event(directory,kind,operation):
    directory=_private_directory(directory)
    if kind not in ("sqlite_recovery","native_recovery","bundle_verification"):
        raise ValueError("Invalid recovery event kind")
    started=time.monotonic()
    try:
        result=operation()
    except Exception:
        _save(directory,kind,"failed",time.monotonic()-started)
        raise
    status="failed" if result.get("passed") is False else "completed"
    _save(directory,kind,status,time.monotonic()-started)
    return result

def _save(directory,kind,status,duration):
    event={"version":1,"kind":kind,"status":status,"timestamp":int(time.time()),"duration_seconds":round(duration,3)}
    path=directory/("event-"+str(time.time_ns())+"-"+secrets.token_hex(8)+".json")
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as stream:
            json.dump(event,stream)
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        path.unlink(missing_ok=True)
        raise

def history(directory,*,limit=100):
    if type(limit) is not int or not 1<=limit<=1000:
        raise ValueError("History limit must be 1 to 1000")
    directory=_private_directory(directory)
    rows=[]
    for path in sorted(directory.glob("event-*.json"),reverse=True)[:limit]:
        try:
            meta=path.lstat()
            if not stat.S_ISREG(meta.st_mode) or meta.st_size>4096 or meta.st_mode & 0o077:continue
            with path.open("rb") as stream:row=json.loads(stream.read(4097))
            if not isinstance(row,dict) or row.get("version")!=1:continue
            if row.get("kind") not in ("sqlite_recovery","native_recovery","bundle_verification") or row.get("status") not in ("completed","failed"):continue
            stamp=row.get("timestamp")
            duration=row.get("duration_seconds")
            if type(stamp) is not int or stamp<0 or type(duration) not in (float,int) or not math.isfinite(duration) or duration<0:continue
            rows.append({"kind":row["kind"],"status":row["status"],"timestamp":stamp,"duration_seconds":duration})
        except (OSError,ValueError,TypeError):continue
    return sorted(rows,key=lambda row:row["timestamp"],reverse=True)

def health(directory,history_directory,*,max_age_hours=24,now=None):
    if type(max_age_hours) is not int or not 1<=max_age_hours<=8760:raise ValueError("Invalid backup age threshold")
    directory=_private_directory(directory)
    now=time.time() if now is None else now
    ages=[]
    for path in directory.glob("*.enc"):
        try:
            a=path.lstat()
            b=path.with_name(path.name+".manifest").lstat()
            if all(stat.S_ISREG(m.st_mode) and m.st_size>0 and not m.st_mode & 0o077 for m in (a,b)):
                ages.append(max(0,(now-min(a.st_mtime,b.st_mtime))/3600))
        except FileNotFoundError:continue
    events=history(history_directory)
    drills=[row for row in events if row["kind"] in ("sqlite_recovery","native_recovery")]
    latest=min(ages) if ages else None
    return {"status":"attention" if latest is None or latest>max_age_hours or not drills or drills[0]["status"]!="completed" else "local_checks_ok","complete_file_pairs":len(ages),"latest_pair_age_hours":round(latest,3) if latest is not None else None,"max_age_hours":max_age_hours,"latest_recovery_event":drills[0] if drills else None,"recent_events":len(events),"application_recovery_verified":False}

def show_report(result,*,as_json=False,stream=None):
    stream=sys.stdout if stream is None else stream
    if as_json:print(json.dumps(result),file=stream)
    else:
        print("MSS PayWeb · Backup monitoring",file=stream)
        for row in result if isinstance(result,list) else [result]:
            print(json.dumps(row,ensure_ascii=False),file=stream)
        print("Local metadata and history only; independent recovery validation required.",file=stream)
    return int(isinstance(result,dict) and result.get("status")=="attention")
