"""Rotate backup encryption keys without creating plaintext files."""
import json
import os
import sys
import tempfile
from pathlib import Path
from cryptography.fernet import InvalidToken
from .cli_backup_crypto import load_key, _read, _write_new, MAX_TOKEN, MAX_PLAINTEXT
from .cli_backup_stream import MAGIC, HEADER, LENGTH, MAX_RECORD, CHUNK, _exact, _record
from .cli_database_backup import existing_file

def rotate_stream(src,dst,old,new):
    if _exact(src,len(MAGIC))!=MAGIC:
        raise ValueError("Unsupported encrypted backup format")
    identity=_exact(src,16)
    replacement=os.urandom(16)
    dst.write(MAGIC+replacement)
    index=0
    while True:
        length=LENGTH.unpack(_exact(src,LENGTH.size))[0]
        if not 1<=length<=MAX_RECORD:
            raise ValueError("Invalid encrypted record length")
        try:record=old.decrypt(_exact(src,length))
        except InvalidToken:raise ValueError("Backup authentication failed") from None
        if len(record)<HEADER.size:raise ValueError("Invalid authenticated record")
        actual,sequence,final=HEADER.unpack(record[:HEADER.size])
        data=record[HEADER.size:]
        if actual!=identity or sequence!=index:
            raise ValueError("Encrypted record sequence mismatch")
        if final==1:
            if data or src.read(1):raise ValueError("Invalid encrypted backup ending")
            _record(dst,new,replacement,index,1,b"")
            return
        if final!=0 or not 1<=len(data)<=CHUNK:
            raise ValueError("Invalid encrypted record")
        _record(dst,new,replacement,index,0,data)
        index+=1

def rotate_backup(source,destination,old_key,new_key,*,streaming=False):
    source=existing_file(source)
    destination=Path(destination).absolute()
    old=load_key(old_key)
    new=load_key(new_key)
    # Reject equivalent key material using an authenticated probe, not private attributes.
    probe=old.encrypt(b"pyweb-backup-key-rotation")
    try:new.decrypt(probe)
    except InvalidToken:pass
    else:raise ValueError("New backup key must differ from old key")
    if streaming:
        fd,name=tempfile.mkstemp(prefix=".pyweb-rotation-",dir=destination.parent)
        stage=Path(name)
        try:
            with os.fdopen(fd,"wb") as dst, source.open("rb") as src:
                rotate_stream(src,dst,old,new)
                dst.flush()
                os.fsync(dst.fileno())
            size=stage.stat().st_size
            os.link(stage,destination)
        finally:
            stage.unlink(missing_ok=True)
    else:
        try:data=old.decrypt(_read(source,MAX_TOKEN))
        except InvalidToken:raise ValueError("Backup authentication failed") from None
        if len(data)>MAX_PLAINTEXT:raise ValueError("Backup exceeds supported size")
        token=new.encrypt(data)
        _write_new(destination,token)
        size=len(token)
    return {"operation":"rotate","format":"pyweb-stream-v1" if streaming else "fernet","size_bytes":size,"source_preserved":True}

def show_rotation(source,destination,old_key,new_key,*,streaming=False,as_json=False,stream=None):
    stream=sys.stdout if stream is None else stream
    result=rotate_backup(source,destination,old_key,new_key,streaming=streaming)
    if as_json:print(json.dumps(result),file=stream)
    else:
        print("MSS PayWeb · Backup key rotation",file=stream)
        print("Re-encrypted backup created; original preserved",file=stream)
        print("Verify recovery with the new key before retiring the old key",file=stream)
    return 0
