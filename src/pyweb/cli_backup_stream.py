"""Versioned chunked authenticated backup format using Fernet records."""
import os
import struct
import tempfile
from pathlib import Path
from cryptography.fernet import InvalidToken
from .cli_backup_crypto import load_key
from .cli_database_backup import existing_file

MAGIC=b"PYWEB-BACKUP-STREAM-1\n"
CHUNK=1024*1024
MAX_RECORD=2*CHUNK
HEADER=struct.Struct(">16sQB")
LENGTH=struct.Struct(">I")

def _exact(stream,size):
    data=stream.read(size)
    if len(data)!=size:raise ValueError("Truncated encrypted backup")
    return data

def _record(out,cipher,identity,index,final,data):
    token=cipher.encrypt(HEADER.pack(identity,index,final)+data)
    out.write(LENGTH.pack(len(token)))
    out.write(token)

def encrypt_stream(src,dst,cipher):
    identity=os.urandom(16)
    dst.write(MAGIC+identity)
    index=0
    while True:
        data=src.read(CHUNK)
        if not data:break
        _record(dst,cipher,identity,index,0,data)
        index+=1
    _record(dst,cipher,identity,index,1,b"")

def decrypt_stream(src,dst,cipher):
    if _exact(src,len(MAGIC))!=MAGIC:raise ValueError("Unsupported encrypted backup format")
    identity=_exact(src,16)
    index=0
    while True:
        length=LENGTH.unpack(_exact(src,LENGTH.size))[0]
        if not 1<=length<=MAX_RECORD:raise ValueError("Invalid encrypted record length")
        try:record=cipher.decrypt(_exact(src,length))
        except InvalidToken:raise ValueError("Backup authentication failed") from None
        if len(record)<HEADER.size:raise ValueError("Invalid authenticated record")
        actual,sequence,final=HEADER.unpack(record[:HEADER.size])
        data=record[HEADER.size:]
        if actual!=identity or sequence!=index:raise ValueError("Encrypted record sequence mismatch")
        if final==1:
            if data or src.read(1):raise ValueError("Invalid encrypted backup ending")
            return
        if final!=0 or not 1<=len(data)<=CHUNK:raise ValueError("Invalid encrypted record")
        dst.write(data)
        index+=1

def transform_stream(source,destination,key_file,*,decrypt=False):
    source=existing_file(source)
    destination=Path(destination).absolute()
    cipher=load_key(key_file)
    # Stage privately; publish only after authenticating the entire input.
    # Hard-link publication refuses an existing destination atomically.
    fd,name=tempfile.mkstemp(prefix=".pyweb-backup-",dir=destination.parent)
    stage=Path(name)
    try:
        with os.fdopen(fd,"wb") as dst:
            with source.open("rb") as src:
                (decrypt_stream if decrypt else encrypt_stream)(src,dst,cipher)
            dst.flush()
            os.fsync(dst.fileno())
        size=stage.stat().st_size
        os.link(stage,destination)
        return {"operation":"decrypt" if decrypt else "encrypt","format":"pyweb-stream-v1","size_bytes":size,"authenticated":True}
    finally:
        stage.unlink(missing_ok=True)
