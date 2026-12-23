"""Read-only backup inventory and checksums; retention planning never deletes files."""
import hashlib
import hmac
import json
import re
import stat
import sys
import time
from pathlib import Path
from datetime import datetime, timezone
from .cli_database_backup import existing_file
from .cli_tables import show_records

SUFFIXES={".db",".sqlite",".sqlite3",".dump",".sql",".enc"}

def checksum(path):
    path=existing_file(path)
    digest=hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b""):
            digest.update(chunk)
    return digest.hexdigest()

def inventory(directory,*,older_than=None,now=None):
    directory=Path(directory)
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError("Expected an existing backup directory, not a symbolic link")
    if older_than is not None and (type(older_than) is not int or not 1<=older_than<=36500):
        raise ValueError("Retention age must be between 1 and 36500 days")
    cutoff=(time.time() if now is None else now)-older_than*86400 if older_than is not None else None
    rows=[]
    for path in sorted(directory.iterdir()):
        if path.suffix.lower() not in SUFFIXES:continue
        try:metadata=path.lstat()
        except FileNotFoundError:continue
        if not stat.S_ISREG(metadata.st_mode):continue
        if cutoff is not None and metadata.st_mtime>=cutoff:continue
        rows.append({"File":path.name,"Bytes":metadata.st_size,"Modified UTC":datetime.fromtimestamp(metadata.st_mtime,timezone.utc).isoformat(),"Owner only":not bool(metadata.st_mode & 0o077)})
    return rows

def show_inventory(directory,*,older_than=None,as_json=False,color_mode=None,stream=None):
    rows=inventory(directory,older_than=older_than)
    title="Backup inventory" if older_than is None else "Retention candidates (preview only)"
    show_records(title,("File","Bytes","Modified UTC","Owner only"),rows,as_json=as_json,color_mode=color_mode,stream=stream)
    return 0

def show_checksum(path,*,expected=None,as_json=False,stream=None):
    stream=sys.stdout if stream is None else stream
    if expected is not None and not re.fullmatch(r"[a-fA-F0-9]{64}",expected):
        raise ValueError("Expected a 64-character SHA-256 digest")
    digest=checksum(path)
    matches=None if expected is None else hmac.compare_digest(digest,expected.lower())
    result={"sha256":digest,"matches":matches}
    if as_json:print(json.dumps(result),file=stream)
    else:
        print("SHA-256: "+digest,file=stream)
        if matches is not None:print("Checksum matches" if matches else "Checksum mismatch",file=stream)
    return int(matches is False)

def backup_inventory_summary(directory):
    rows=inventory(directory)
    return {"count":len(rows),"bytes":sum(r["Bytes"] for r in rows),"nonprivate":tuple(r["File"] for r in rows if not r["Owner only"])}

def backup_inventory_by_suffix(directory):
    from collections import Counter
    return dict(Counter(Path(r["File"]).suffix.lower() for r in inventory(directory)))

def backup_latest(directory,*,count=1):
    if type(count) is not int or not 1<=count<=1000: raise ValueError("Invalid count")
    return tuple(sorted(inventory(directory),key=lambda r:(r["Modified UTC"],r["File"]),reverse=True)[:count])

def backup_retention_plan(directory,*,keep=3,older_than=30,now=None):
    if type(keep) is not int or not 1<=keep<=1000: raise ValueError("Invalid retention count")
    protected={r["File"] for r in backup_latest(directory,count=keep)}
    return tuple(r for r in inventory(directory,older_than=older_than,now=now) if r["File"] not in protected)

def backup_retention_report(directory,**policy):
    rows=backup_retention_plan(directory,**policy)
    return {"files":tuple(r["File"] for r in rows),"bytes":sum(r["Bytes"] for r in rows),"deleted":0}

def backup_require_private(directory):
    report=backup_inventory_summary(directory)
    if report["nonprivate"]: raise ValueError("Backup permissions too broad")
    return report

def backup_checksum_manifest(directory,*,maximum=100):
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError("Invalid limit")
    rows=inventory(directory)
    if len(rows)>maximum: raise ValueError("Backup inventory exceeds limit")
    return {r["File"]:checksum(Path(directory)/r["File"]) for r in rows}

def backup_verify_manifest(directory,manifest,**policy):
    if not isinstance(manifest,dict) or any(not isinstance(v,str) or not re.fullmatch(r"[a-f0-9]{64}",v) for v in manifest.values()): raise ValueError("Invalid manifest")
    actual=backup_checksum_manifest(directory,**policy)
    return actual.keys()==manifest.keys() and all(hmac.compare_digest(v,manifest[k]) for k,v in actual.items())

def backup_require_manifest(directory,manifest,**policy):
    if not backup_verify_manifest(directory,manifest,**policy): raise ValueError("Backup checksum mismatch")
    return True

def backup_inventory_diff(before,after):
    a={r["File"]:r for r in before};b={r["File"]:r for r in after}
    return {"added":tuple(sorted(b.keys()-a.keys())),"removed":tuple(sorted(a.keys()-b.keys())),"changed":tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}
