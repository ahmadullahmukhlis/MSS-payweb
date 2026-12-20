"""Isolated SQLite recovery drill for authenticated backup bundles."""
import json
import sqlite3
import sys
import tempfile
import time
from contextlib import closing
from pathlib import Path
from .cli_backup_bundle import verify_bundle, _private_directory
from .cli_backup_crypto import load_key
from .cli_backup_stream import decrypt_stream
from .cli_database_backup import existing_file, copy_database, verify_database
from .cli_backup_inventory import checksum

def recovery_drill(source,key_file,workspace):
    start=time.monotonic()
    source=existing_file(source)
    workspace=_private_directory(workspace)
    report=verify_bundle(source,key_file)
    if report["backend"]!="sqlite":
        raise ValueError("Recovery drills currently support SQLite bundles only")
    original_digest=checksum(source)
    cipher=load_key(key_file)
    with tempfile.TemporaryDirectory(prefix=".pyweb-recovery-",dir=workspace) as name:
        root=Path(name)
        # Snapshot ciphertext and its manifest in the private workspace.
        # Verify the exact snapshot before materializing its contents.
        import shutil
        encrypted=root/source.name
        shutil.copyfile(source,encrypted)
        shutil.copyfile(existing_file(source.with_name(source.name+".manifest")),root/(source.name+".manifest"))
        snapshot=verify_bundle(encrypted,key_file)
        if snapshot["backend"]!="sqlite" or checksum(encrypted)!=original_digest:
            raise ValueError("Backup changed during recovery preparation")
        plaintext=root/"recovered-source.db"
        import os
        fd=os.open(plaintext,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"wb") as dst, encrypted.open("rb") as src:
            decrypt_stream(src,dst,cipher)
        verify_database(plaintext)
        restored=root/"restored.db"
        copy_database(plaintext,restored)
        with closing(sqlite3.connect(restored.as_uri()+"?mode=ro",uri=True)) as db:
            db.execute("PRAGMA trusted_schema=OFF")
            table_count=db.execute("SELECT count(*) FROM sqlite_schema WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchone()[0]
            foreign_key_violations=sum(1 for _ in db.execute("PRAGMA foreign_key_check"))
    return {"backend":"sqlite","bundle_authenticated":True,"restore_integrity_verified":True,"table_count":table_count,"foreign_key_violations":foreign_key_violations,"passed":foreign_key_violations==0,"elapsed_seconds":round(time.monotonic()-start,3),"application_recovery_verified":False}

def show_drill(source,key_file,workspace,*,as_json=False,stream=None):
    stream=sys.stdout if stream is None else stream
    result=recovery_drill(source,key_file,workspace)
    if as_json:print(json.dumps(result),file=stream)
    else:
        print("MSS PayWeb · SQLite disaster recovery drill",file=stream)
        for key,value in result.items():print(key.replace("_"," ").capitalize()+": "+str(value),file=stream)
        print("Application-level recovery testing remains required.",file=stream)
    return 0 if result["passed"] else 1
