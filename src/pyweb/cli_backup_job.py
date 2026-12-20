"""One-shot backup jobs for external schedulers; retention remains non-destructive."""
import json
import os
import re
import secrets
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from .cli_database_backup import configured_sqlite_file, copy_database
from .cli_native_backup import native_backup
from .cli_backup_inventory import checksum, inventory

def backup_job(url,directory,*,keep_days=30):
    if type(keep_days) is not int or not 1<=keep_days<=36500:
        raise ValueError("Retention age must be between 1 and 36500 days")
    directory=Path(directory).absolute()
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError("Expected an existing private backup directory")
    if directory.stat().st_mode & 0o077:
        raise ValueError("Backup directory must have owner-only permissions")
    backend=url.get_backend_name()
    suffix={"sqlite":".db","postgresql":".dump","mysql":".sql"}.get(backend)
    if suffix is None:raise ValueError("Unsupported backup backend")
    stamp=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    name="pyweb-"+backend+"-"+stamp+"-"+secrets.token_hex(8)+suffix
    destination=directory/name
    # Native and SQLite helpers create their output exclusively. Keep partial
    # files out of inventory until the entire backup has been produced.
    with tempfile.TemporaryDirectory(prefix=".pyweb-job-",dir=directory) as workspace:
        stage=Path(workspace)/name
        if backend=="sqlite":
            result=copy_database(configured_sqlite_file(url),stage)
        else:
            result=native_backup(url,stage)
        digest=checksum(stage)
        os.link(stage,destination)
    candidates=retention_preview(directory,days=keep_days)
    return {"file":name,"backend":backend,"size_bytes":result["size_bytes"],"sha256":digest,"integrity_verified":result["verified"],"retention_days":keep_days,"retention_candidates":len(candidates),"deleted":0}

def retention_preview(directory,*,days):
    pattern=re.compile(r"pyweb-(sqlite|postgresql|mysql)-[0-9]{8}T[0-9]{6}Z-[a-f0-9]{16}\.(db|dump|sql)")
    return [row for row in inventory(directory,older_than=days) if pattern.fullmatch(row["File"])]

def show_job(url,directory,*,keep_days=30,as_json=False,stream=None):
    stream=sys.stdout if stream is None else stream
    result=backup_job(url,directory,keep_days=keep_days)
    if as_json:print(json.dumps(result),file=stream)
    else:
        print("MSS PayWeb · Scheduled backup job",file=stream)
        for key,value in result.items():
            print(key.replace("_"," ").capitalize()+": "+str(value),file=stream)
        print("Retention preview only; no backups deleted.",file=stream)
    return 0
