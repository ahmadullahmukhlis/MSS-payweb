"""Guarded native recovery drills for explicitly provisioned disposable databases."""
import json
import os
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path
from sqlalchemy import create_engine, inspect
from .cli_backup_bundle import verify_bundle, _private_directory
from .cli_backup_crypto import load_key
from .cli_backup_stream import decrypt_stream
from .cli_database_backup import existing_file
from .cli_native_backup import native_restore

def validate_target(target, application, *, confirmed=False):
    if not confirmed:raise ValueError("Recovery drill requires --yes-disposable")
    if target.get_backend_name() not in ("postgresql","mysql"):
        raise ValueError("Unsupported recovery target backend")
    if target.query or not target.host or not target.username:
        raise ValueError("Explicit recovery host and username required; URL options unsupported")
    if not re.fullmatch(r"pyweb_recovery_[a-z0-9_]{8,40}",target.database or ""):
        raise ValueError("Use a dedicated database named pyweb_recovery_<unique_id>")
    # Reject even when different hosts or credentials are supplied: aliases can
    # resolve to the same server. This is not proof of server isolation.
    if (target.database or "").casefold()==(application.database or "").casefold():
        raise ValueError("Recovery target must not use the application database name")

def inspect_target(url, *, require_empty=False):
    engine=create_engine(url)
    try:
        inspector=inspect(engine)
        schemas=[None]
        if url.get_backend_name()=="postgresql":
            schemas=[schema for schema in inspector.get_schema_names()
                     if schema!="information_schema" and not schema.startswith("pg_")]
        tables=views=0
        for schema in schemas:
            tables+=len(inspector.get_table_names(schema=schema))
            views+=len(inspector.get_view_names(schema=schema))
            if require_empty and hasattr(inspector,"get_sequence_names") and url.get_backend_name()=="postgresql":
                if inspector.get_sequence_names(schema=schema):
                    raise ValueError("Recovery target contains sequences")
        if require_empty and (tables or views):
            raise ValueError("Recovery target contains tables or views")
        return {"table_count":tables,"view_count":views}
    finally:
        engine.dispose()

def native_recovery_drill(source,key_file,workspace,target,application,*,confirmed=False):
    start=time.monotonic()
    validate_target(target,application,confirmed=confirmed)
    source=existing_file(source)
    workspace=_private_directory(workspace)
    with tempfile.TemporaryDirectory(prefix=".pyweb-native-recovery-",dir=workspace) as name:
        root=Path(name)
        encrypted=root/source.name
        shutil.copyfile(source,encrypted)
        shutil.copyfile(existing_file(source.with_name(source.name+".manifest")),root/(source.name+".manifest"))
        report=verify_bundle(encrypted,key_file)
        if report["backend"]!=target.get_backend_name():
            raise ValueError("Backup backend does not match recovery target")
        inspect_target(target,require_empty=True)
        # Only trusted dumps and restricted credentials are permitted. Native
        # SQL can execute statements, so this is not a sandbox.
        plaintext=root/"restore-input"
        fd=os.open(plaintext,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"wb") as dst, encrypted.open("rb") as src:
            decrypt_stream(src,dst,load_key(key_file))
        native_restore(target,plaintext,confirmed=True,empty_target=True)
        counts=inspect_target(target)
    return {"backend":report["backend"],"bundle_authenticated":True,"native_restore_completed":True,**counts,"elapsed_seconds":round(time.monotonic()-start,3),"application_recovery_verified":False,"target_retained":True}

def show_native_drill(source,key_file,workspace,target,application,*,confirmed=False,as_json=False,stream=None):
    stream=sys.stdout if stream is None else stream
    result=native_recovery_drill(source,key_file,workspace,target,application,confirmed=confirmed)
    if as_json:print(json.dumps(result),file=stream)
    else:
        print("MSS PayWeb · Native database recovery drill",file=stream)
        for key,value in result.items():print(key.replace("_"," ").capitalize()+": "+str(value),file=stream)
        print("Disposable target retained for independent validation; no database dropped.",file=stream)
    return 0
