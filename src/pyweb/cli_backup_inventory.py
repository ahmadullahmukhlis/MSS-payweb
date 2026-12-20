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
