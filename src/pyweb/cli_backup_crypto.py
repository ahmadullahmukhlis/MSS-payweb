"""Bounded authenticated backup encryption using the standard Fernet format."""
import json
import os
import stat
import sys
from pathlib import Path
from cryptography.fernet import Fernet, InvalidToken
from .cli_database_backup import existing_file

MAX_PLAINTEXT=64*1024*1024
MAX_TOKEN=90*1024*1024

def _read(path,limit):
    path=existing_file(path)
    with path.open("rb") as stream:
        data=stream.read(limit+1)
    if len(data)>limit:raise ValueError("File exceeds supported encryption size")
    return data

def _write_new(path,data):
    path=Path(path)
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    try:
        with os.fdopen(fd,"wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        path.unlink(missing_ok=True)
        raise

def create_key(path):
    _write_new(path,Fernet.generate_key()+b"\n")

def load_key(path):
    path=existing_file(path)
    if path.stat().st_mode & 0o077:
        raise ValueError("Key file must have owner-only permissions")
    try:return Fernet(_read(path,128).strip())
    except (ValueError,TypeError):raise ValueError("Invalid backup encryption key") from None

def transform(source,destination,key_file,*,decrypt=False):
    cipher=load_key(key_file)
    if decrypt:
        try:data=cipher.decrypt(_read(source,MAX_TOKEN))
        except InvalidToken:raise ValueError("Backup authentication failed") from None
        if len(data)>MAX_PLAINTEXT:raise ValueError("Decrypted backup exceeds supported size")
    else:data=cipher.encrypt(_read(source,MAX_PLAINTEXT))
    _write_new(destination,data)
    return {"operation":"decrypt" if decrypt else "encrypt","size_bytes":len(data),"authenticated":True}

def run_crypto(action,*,source=None,destination=None,key_file=None,as_json=False,stream=None,streaming=False):
    stream=sys.stdout if stream is None else stream
    if action=="key":
        create_key(key_file)
        result={"operation":"key","created":True}
    elif action in ("encrypt","decrypt"):
        if streaming:
            from .cli_backup_stream import transform_stream
            result=transform_stream(source,destination,key_file,decrypt=action=="decrypt")
        else:result=transform(source,destination,key_file,decrypt=action=="decrypt")
    else:raise ValueError("Unknown backup encryption operation")
    if as_json:print(json.dumps(result),file=stream)
    else:
        print("MSS PayWeb · Backup "+action,file=stream)
        print("Completed",file=stream)
        if "size_bytes" in result:print("Output bytes: "+str(result["size_bytes"]),file=stream)
    return 0
