import hashlib
import hmac
import re

def transfer(source,destination,name,target,*,expected_sha256,max_bytes,expected_size=None,overwrite=True):
    if not isinstance(expected_sha256,str) or not re.fullmatch(r"[a-fA-F0-9]{64}",expected_sha256):raise ValueError("Invalid digest")
    if type(max_bytes) is not int or max_bytes<0 or type(overwrite) is not bool or (expected_size is not None and (type(expected_size) is not int or not 0<=expected_size<=max_bytes)):raise ValueError("Invalid transfer policy")
    digest=hashlib.sha256()
    with source.open_read(name) as stream:
        def chunks():
            total=0
            while True:
                data=stream.read(65536)
                if not isinstance(data,bytes):raise TypeError("Expected binary stream")
                if not data:break
                total+=len(data)
                if total>max_bytes or (expected_size is not None and total>expected_size):raise ValueError("Transfer size mismatch")
                digest.update(data)
                yield data
            if expected_size is not None and total!=expected_size:raise ValueError("Transfer size mismatch")
            if not hmac.compare_digest(digest.hexdigest(),expected_sha256.lower()):raise ValueError("Digest mismatch")
        return destination.put_stream(target,chunks(),max_bytes=max_bytes,overwrite=overwrite)

def validate_transfer(expected_sha256,max_bytes):
    if not isinstance(expected_sha256,str) or len(expected_sha256)!=64 or any(c not in "0123456789abcdef" for c in expected_sha256) or type(max_bytes) is not int or max_bytes<0:raise ValueError("Invalid transfer policy")
    return expected_sha256,max_bytes

def read_chunks(stream,*,max_bytes):
    if type(max_bytes) is not int or max_bytes<0:raise ValueError("Invalid byte limit")
    total=0
    while True:
        requested=min(65536,max_bytes-total+1)
        data=stream.read(requested)
        if not isinstance(data,bytes) or len(data)>requested:raise TypeError("Expected bytes")
        if not data:return
        total+=len(data)
        if total>max_bytes:raise ValueError("Transfer exceeds budget")
        yield data

def object_manifest(storage,name,*,max_bytes):
    digest=hashlib.sha256();size=0
    with storage.open_read(name) as stream:
        for chunk in read_chunks(stream,max_bytes=max_bytes):digest.update(chunk);size+=len(chunk)
    return {"bytes":size,"sha256":digest.hexdigest()}

def verify_source(source,name,*,expected_sha256,max_bytes):
    validate_transfer(expected_sha256,max_bytes)
    manifest=object_manifest(source,name,max_bytes=max_bytes)
    if manifest["sha256"]!=expected_sha256:raise ValueError("Digest mismatch")
    return manifest

def transfer_checked(source,destination,name,target,*,expected_sha256,max_bytes):
    validate_transfer(expected_sha256,max_bytes)
    if source is destination and name==target:raise ValueError("Identical source and target")
    digest=hashlib.sha256()
    with source.open_read(name) as stream:
        def chunks():
            for data in read_chunks(stream,max_bytes=max_bytes):digest.update(data);yield data
            if digest.hexdigest()!=expected_sha256:raise ValueError("Digest mismatch")
        return destination.put_stream(target,chunks(),max_bytes=max_bytes)

def transfer_buffered(source,destination,name,target,*,expected_sha256,max_bytes=1048576):
    validate_transfer(expected_sha256,max_bytes)
    if source is destination and name==target:raise ValueError("Identical source and target")
    with source.open_read(name) as stream:data=b"".join(read_chunks(stream,max_bytes=max_bytes))
    if hashlib.sha256(data).hexdigest()!=expected_sha256:raise ValueError("Digest mismatch")
    return destination.put_stream(target,[data],max_bytes=max_bytes)

def transfer_report(source,destination,name,target,*,expected_sha256,max_bytes):
    result=transfer_checked(source,destination,name,target,expected_sha256=expected_sha256,max_bytes=max_bytes)
    return {"result":result,"target":target,"sha256":expected_sha256}

def verify_destination(destination,target,*,expected_sha256,max_bytes):
    return verify_source(destination,target,expected_sha256=expected_sha256,max_bytes=max_bytes)

def transfer_verified(source,destination,name,target,*,expected_sha256,max_bytes):
    report=transfer_report(source,destination,name,target,expected_sha256=expected_sha256,max_bytes=max_bytes)
    return {**report,"manifest":verify_destination(destination,target,expected_sha256=expected_sha256,max_bytes=max_bytes)}

def compare_disks(source,destination,name,target,*,max_bytes):
    return object_manifest(source,name,max_bytes=max_bytes)==object_manifest(destination,target,max_bytes=max_bytes)

