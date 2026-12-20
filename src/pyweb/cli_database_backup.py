"""SQLite backup and verification; offline restore to a new file only."""
import json
import os
import sqlite3
import stat
import sys
from contextlib import closing
from pathlib import Path

def existing_file(path):
    path=Path(path).absolute()
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("Expected a regular database file, not a symbolic link")
    return path

def verify_database(path):
    path=existing_file(path)
    try:
        with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True,timeout=5)) as connection:
            connection.execute("PRAGMA trusted_schema=OFF")
            rows=connection.execute("PRAGMA integrity_check").fetchall()
            if rows!=[("ok",)]:
                raise ValueError("SQLite integrity check failed")
    except sqlite3.Error:
        raise ValueError("Unable to verify SQLite database") from None
    return {"verified":True,"size_bytes":path.stat().st_size}

def copy_database(source,destination):
    source=existing_file(source)
    destination=Path(destination).absolute()
    if not destination.parent.is_dir():
        raise ValueError("Destination directory must already exist")
    # Exclusive creation: never overwrite a database or follow a destination symlink.
    fd=os.open(destination,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    os.close(fd)
    try:
        with closing(sqlite3.connect(source.as_uri()+"?mode=ro",uri=True,timeout=5)) as src:
            with closing(sqlite3.connect(destination,timeout=5)) as dst:
                src.execute("PRAGMA trusted_schema=OFF")
                dst.execute("PRAGMA trusted_schema=OFF")
                src.backup(dst,pages=128)
                dst.commit()
        return verify_database(destination)
    except BaseException as exc:
        destination.unlink(missing_ok=True)
        if isinstance(exc,sqlite3.Error):
            raise ValueError("SQLite backup operation failed") from None
        raise

def configured_sqlite_file(url):
    if url.get_backend_name()!="sqlite" or not url.database or url.database==":memory:" or url.database.startswith("file:") or url.query:
        raise ValueError("Only ordinary file-based SQLite databases are supported")
    return existing_file(url.database)

def run_backup_command(action,*,source=None,destination=None,confirmed=False,as_json=False,stream=None):
    stream=sys.stdout if stream is None else stream
    if action=="verify":
        result=verify_database(source)
    elif action=="backup":
        result=copy_database(source,destination)
    elif action=="restore":
        if not confirmed:raise ValueError("Restore requires --yes")
        verify_database(source)
        result=copy_database(source,destination)
    else:raise ValueError("Unknown backup operation")
    result={"operation":action,**result}
    if as_json:print(json.dumps(result),file=stream)
    else:
        print("MSS PayWeb · SQLite "+action,file=stream)
        print("Integrity check: OK",file=stream)
        print(f'Size: {result["size_bytes"]} bytes',file=stream)
    return 0
