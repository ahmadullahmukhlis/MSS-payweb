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

import hashlib
import hmac
import io

def stream_budget(maximum):
    if type(maximum) is not int or not 0<=maximum<=2**40: raise ValueError("Invalid byte budget")
    return maximum

class _LimitedReader:
    def __init__(self,source,maximum):
        self.source,self.maximum,self.total=source,stream_budget(maximum),0
    def read(self,size):
        data=self.source.read(min(size,self.maximum-self.total+1))
        if not isinstance(data,bytes): raise TypeError("Expected binary source")
        self.total+=len(data)
        if self.total>self.maximum: raise ValueError("Input budget exceeded")
        return data

class _VerifiedWriter:
    def __init__(self,target,maximum):
        self.target,self.maximum,self.total,self.digest=target,stream_budget(maximum),0,hashlib.sha256()
    def write(self,data):
        self.total+=len(data)
        if self.total>self.maximum: raise ValueError("Output budget exceeded")
        self.digest.update(data)
        return self.target.write(data) if self.target is not None else len(data)
    def report(self):
        return {"bytes":self.total,"sha256":self.digest.hexdigest()}

def verify_encrypted_stream(source,cipher,*,maximum=2**30):
    sink=_VerifiedWriter(None,maximum)
    decrypt_stream(source,sink,cipher)
    return sink.report()

def verify_encrypted_file(source,key_file,*,maximum=2**30):
    with existing_file(source).open("rb") as stream: return verify_encrypted_stream(stream,load_key(key_file),maximum=maximum)

def require_backup_digest(report,expected):
    if not isinstance(expected,str) or len(expected)!=64 or not expected.isascii() or not hmac.compare_digest(report["sha256"],expected): raise ValueError("Backup digest mismatch")
    return report

def verify_backup_file_digest(source,key_file,expected,**limits):
    return require_backup_digest(verify_encrypted_file(source,key_file,**limits),expected)

def encrypt_stream_bounded(source,destination,cipher,*,maximum=2**30):
    reader=_LimitedReader(source,maximum)
    encrypt_stream(reader,destination,cipher)
    return reader.total

def decrypt_stream_bounded(source,destination,cipher,*,maximum=2**30,expected=None):
    # Do not expose unauthenticated or incomplete plaintext to the destination.
    with tempfile.TemporaryFile(mode="w+b") as stage:
        sink=_VerifiedWriter(stage,maximum)
        decrypt_stream(source,sink,cipher)
        report=sink.report()
        if expected is not None: require_backup_digest(report,expected)
        stage.seek(0)
        while data:=stage.read(CHUNK): destination.write(data)
        return report

def backup_stream_format(source):
    with existing_file(source).open("rb") as stream: return stream.read(len(MAGIC))==MAGIC

def backup_stream_restore(source,destination,key_file,*,maximum=2**30,expected=None):
    source=existing_file(source); destination=Path(destination).absolute()
    fd,name=tempfile.mkstemp(prefix=".pyweb-restore-",dir=destination.parent)
    stage=Path(name)
    try:
        with os.fdopen(fd,"wb") as dst,source.open("rb") as src:
            sink=_VerifiedWriter(dst,maximum)
            decrypt_stream(src,sink,load_key(key_file))
            report=sink.report()
            if expected is not None: require_backup_digest(report,expected)
            dst.flush();os.fsync(dst.fileno())
        os.link(stage,destination)
        return report
    finally: stage.unlink(missing_ok=True)

def backup_stream_matches(source,key_file,expected,**limits):
    report=verify_encrypted_file(source,key_file,**limits)
    return isinstance(expected,str) and expected.isascii() and hmac.compare_digest(report["sha256"],expected)
