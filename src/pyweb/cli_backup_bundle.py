"""Encrypted backup bundles with authenticated manifests and read-only recovery checks."""
import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from cryptography.fernet import InvalidToken
from .cli_backup_job import backup_job
from .cli_backup_crypto import load_key
from .cli_backup_stream import encrypt_stream, decrypt_stream
from .cli_backup_inventory import checksum
from .cli_database_backup import existing_file

class DigestSink:
    def __init__(self):
        self.digest=hashlib.sha256()
        self.size=0
    def write(self,data):
        self.digest.update(data)
        self.size+=len(data)
        return len(data)

def _private_directory(directory):
    directory=Path(directory).absolute()
    if directory.is_symlink() or not directory.is_dir() or directory.stat().st_mode & 0o077:
        raise ValueError("Expected a private backup directory with owner-only permissions")
    return directory

def encrypted_job(url,directory,key_file,*,keep_days=30):
    directory=_private_directory(directory)
    cipher=load_key(key_file)
    with tempfile.TemporaryDirectory(prefix=".pyweb-encrypted-job-",dir=directory) as workspace:
        work=Path(workspace)
        result=backup_job(url,work,keep_days=keep_days)
        source=work/result["file"]
        filename=result["file"]+".enc"
        encrypted=work/filename
        fd=os.open(encrypted,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"wb") as dst, source.open("rb") as src:
            encrypt_stream(src,dst,cipher)
            dst.flush()
            os.fsync(dst.fileno())
        manifest={"version":1,"file":filename,"backend":result["backend"],"plaintext_sha256":result["sha256"],"plaintext_bytes":result["size_bytes"],"ciphertext_sha256":checksum(encrypted),"integrity_verified":result["integrity_verified"]}
        token=cipher.encrypt(json.dumps(manifest,sort_keys=True).encode())
        sidecar=work/(filename+".manifest")
        fd=os.open(sidecar,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"wb") as stream:
            stream.write(token)
            stream.flush()
            os.fsync(stream.fileno())
        verify_bundle(encrypted,key_file)
        os.link(encrypted,directory/filename)
        try:os.link(sidecar,directory/sidecar.name)
        except BaseException:
            (directory/filename).unlink(missing_ok=True)
            raise
    return {"file":filename,"manifest":filename+".manifest","backend":result["backend"],"authenticated":True,"database_integrity_verified":result["integrity_verified"],"deleted":0}

def verify_bundle(source,key_file):
    source=existing_file(source)
    sidecar=existing_file(source.with_name(source.name+".manifest"))
    cipher=load_key(key_file)
    with sidecar.open("rb") as stream:
        token=stream.read(16385)
    if len(token)>16384:raise ValueError("Backup manifest exceeds size limit")
    try:manifest=json.loads(cipher.decrypt(token))
    except (InvalidToken,ValueError,UnicodeError):
        raise ValueError("Backup manifest authentication failed") from None
    if not isinstance(manifest,dict) or manifest.get("version")!=1 or manifest.get("file")!=source.name:
        raise ValueError("Backup manifest identity mismatch")
    if manifest.get("backend") not in ("sqlite","postgresql","mysql"):
        raise ValueError("Invalid backup manifest backend")
    for field in ("plaintext_sha256","ciphertext_sha256"):
        if not isinstance(manifest.get(field),str) or not re.fullmatch(r"[a-f0-9]{64}",manifest[field]):
            raise ValueError("Invalid backup manifest digest")
    if type(manifest.get("plaintext_bytes")) is not int or manifest["plaintext_bytes"]<0:
        raise ValueError("Invalid backup manifest size")
    if checksum(source)!=manifest["ciphertext_sha256"]:
        raise ValueError("Encrypted backup checksum mismatch")
    sink=DigestSink()
    with source.open("rb") as stream:
        decrypt_stream(stream,sink,cipher)
    if sink.digest.hexdigest()!=manifest["plaintext_sha256"] or sink.size!=manifest["plaintext_bytes"]:
        raise ValueError("Recovered backup digest mismatch")
    return {"file":source.name,"backend":manifest["backend"],"authenticated":True,"plaintext_bytes":sink.size,"database_restore_verified":False}

def show_result(result,*,as_json=False,stream=None):
    stream=sys.stdout if stream is None else stream
    if as_json:print(json.dumps(result),file=stream)
    else:
        print("MSS PayWeb · Encrypted backup bundle",file=stream)
        for key,value in result.items():print(key.replace("_"," ").capitalize()+": "+str(value),file=stream)
        print("Independent database recovery testing remains required.",file=stream)
    return 0
