import hashlib
import hmac
from tempfile import SpooledTemporaryFile

def verify_download(chunks,expected,write,*,max_bytes=104857600,max_chunks=100000,verify_before_write=False):
    if not isinstance(expected,str) or len(expected)!=64 or any(c not in "0123456789abcdef" for c in expected):raise ValueError("Invalid SHA-256 digest")
    if not callable(write) or type(max_bytes) is not int or max_bytes<1 or type(max_chunks) is not int or not 1<=max_chunks<=1000000 or type(verify_before_write) is not bool:raise ValueError("Invalid download configuration")
    digest=hashlib.sha256()
    total=0
    def consume(sink):
        nonlocal total
        for count,chunk in enumerate(chunks,1):
            if not isinstance(chunk,bytes):raise TypeError("Expected bytes")
            total+=len(chunk)
            if total>max_bytes or count>max_chunks:raise ValueError("Download exceeds limit")
            digest.update(chunk)
            sink(chunk)
        if not hmac.compare_digest(digest.hexdigest(),expected):raise ValueError("Download integrity failure")
    if verify_before_write:
        with SpooledTemporaryFile(max_size=1048576,mode="w+b") as stage:
            consume(stage.write)
            stage.seek(0)
            for chunk in iter(lambda:stage.read(65536),b""):write(chunk)
    else:consume(write)
    return total

def validate_digest(expected):
    if not isinstance(expected,str) or len(expected)!=64 or any(c not in "0123456789abcdef" for c in expected):raise ValueError("Invalid SHA-256")
    return expected

def validate_budget(max_bytes,max_chunks):
    if type(max_bytes) is not int or max_bytes<0 or type(max_chunks) is not int or max_chunks<1:raise ValueError("Invalid stream budget")
    return max_bytes,max_chunks

def bounded_download(chunks,*,max_bytes,max_chunks=100000):
    validate_budget(max_bytes,max_chunks);total=0
    iterator=iter(chunks)
    try:
        for i,chunk in enumerate(iterator):
            if i>=max_chunks:raise ValueError("Chunk budget exceeded")
            if not isinstance(chunk,bytes):raise TypeError("Expected bytes")
            total+=len(chunk)
            if total>max_bytes:raise ValueError("Byte budget exceeded")
            yield chunk
    finally:
        close=getattr(iterator,"close",None)
        if callable(close):close()

def download_manifest(chunks,*,max_bytes=104857600,max_chunks=100000):
    digest=hashlib.sha256();total=count=0
    for chunk in bounded_download(chunks,max_bytes=max_bytes,max_chunks=max_chunks):
        total+=len(chunk);count+=1;digest.update(chunk)
    return {"bytes":total,"chunks":count,"sha256":digest.hexdigest()}

def require_manifest_digest(manifest,expected):
    if not hmac.compare_digest(validate_digest(manifest["sha256"]),validate_digest(expected)):raise ValueError("Download integrity failure")
    return manifest

def verified_bytes(chunks,expected,*,max_bytes=1048576,max_chunks=100000):
    validate_digest(expected)
    data=b"".join(bounded_download(chunks,max_bytes=max_bytes,max_chunks=max_chunks))
    if not hmac.compare_digest(hashlib.sha256(data).hexdigest(),expected):raise ValueError("Download integrity failure")
    return data

def verified_write(chunks,expected,write,*,max_bytes=1048576,max_chunks=100000):
    if not callable(write):raise TypeError("Writer required")
    data=verified_bytes(chunks,expected,max_bytes=max_bytes,max_chunks=max_chunks)
    write(data)
    return len(data)

def verify_expected_size(chunks,expected,*,size,max_bytes=1048576,max_chunks=100000):
    if type(size) is not int or not 0<=size<=max_bytes:raise ValueError("Invalid size")
    data=verified_bytes(chunks,expected,max_bytes=max_bytes,max_chunks=max_chunks)
    if len(data)!=size:raise ValueError("Download size mismatch")
    return data

def download_to_storage(storage,name,chunks,expected,*,max_bytes=1048576,max_chunks=100000):
    data=verified_bytes(chunks,expected,max_bytes=max_bytes,max_chunks=max_chunks)
    return storage.put(name,data)

def verify_download_report(chunks,expected,*,max_bytes=104857600,max_chunks=100000):
    validate_digest(expected)
    return require_manifest_digest(download_manifest(chunks,max_bytes=max_bytes,max_chunks=max_chunks),expected)

def manifest_validate(manifest):
    if not isinstance(manifest,dict) or set(manifest)!={"bytes","chunks","sha256"}:
        raise ValueError("Invalid manifest")
    if any(type(manifest[k]) is not int or manifest[k]<0 for k in ("bytes","chunks")):
        raise ValueError("Invalid manifest counts")
    validate_digest(manifest["sha256"])
    return dict(manifest)


def manifest_matches(actual,expected):
    a,b=manifest_validate(actual),manifest_validate(expected)
    return a["bytes"]==b["bytes"] and a["chunks"]==b["chunks"] and hmac.compare_digest(a["sha256"],b["sha256"])


def manifest_require(actual,expected):
    if not manifest_matches(actual,expected):raise ValueError("Manifest mismatch")
    return actual


def manifest_from_bytes(data):
    if not isinstance(data,bytes):raise TypeError("Expected bytes")
    return download_manifest([data],max_bytes=len(data))


def manifest_from_file(path,*,chunk_size=65536,max_bytes=104857600,max_chunks=100000):
    if type(chunk_size) is not int or not 1<=chunk_size<=1048576:raise ValueError("Invalid chunk size")
    with open(path,"rb") as stream:
        return download_manifest(iter(lambda:stream.read(chunk_size),b""),max_bytes=max_bytes,max_chunks=max_chunks)


def manifest_verify_file(path,expected,**options):
    return manifest_require(manifest_from_file(path,**options),expected)


def verified_atomic_download(path,chunks,expected,*,max_bytes=104857600,max_chunks=100000):
    import os
    from pathlib import Path
    from tempfile import NamedTemporaryFile
    validate_digest(expected)
    target=Path(path);temporary=None
    try:
        with NamedTemporaryFile(dir=target.parent,prefix=".download-",delete=False) as stage:
            temporary=stage.name
            total=verify_download(chunks,expected,stage.write,max_bytes=max_bytes,max_chunks=max_chunks)
            stage.flush();os.fsync(stage.fileno())
        os.replace(temporary,target);temporary=None
        return total
    finally:
        if temporary is not None:
            os.unlink(temporary)


def manifest_budget_report(manifest,*,max_bytes,max_chunks):
    row=manifest_validate(manifest);validate_budget(max_bytes,max_chunks)
    return {"fits":row["bytes"]<=max_bytes and row["chunks"]<=max_chunks,
            "remaining_bytes":max(0,max_bytes-row["bytes"]),"remaining_chunks":max(0,max_chunks-row["chunks"])}


def manifest_require_budget(manifest,*,max_bytes,max_chunks):
    if not manifest_budget_report(manifest,max_bytes=max_bytes,max_chunks=max_chunks)["fits"]:
        raise ValueError("Manifest exceeds budget")
    return manifest


def verified_manifest_write(chunks,expected,write,*,max_bytes=104857600,max_chunks=100000):
    row=manifest_validate(expected);manifest_require_budget(row,max_bytes=max_bytes,max_chunks=max_chunks)
    if not callable(write):raise TypeError("Expected writer")
    with SpooledTemporaryFile(max_size=1048576,mode="w+b") as stage:
        digest=hashlib.sha256();total=count=0
        for chunk in bounded_download(chunks,max_bytes=max_bytes,max_chunks=max_chunks):
            stage.write(chunk);digest.update(chunk);total+=len(chunk);count+=1
        manifest_require({"bytes":total,"chunks":count,"sha256":digest.hexdigest()},row)
        stage.seek(0)
        for chunk in iter(lambda:stage.read(65536),b""):write(chunk)
    return total

def content_manifest(manifest):
    v=manifest_validate(manifest)
    return {'bytes':v['bytes'],'sha256':v['sha256']}

def content_matches(left,right):
    a,b=map(content_manifest,(left,right))
    return a['bytes']==b['bytes'] and hmac.compare_digest(a['sha256'],b['sha256'])

def require_content_match(actual,expected):
    if not content_matches(actual,expected): raise ValueError('Content mismatch')
    return manifest_validate(actual)

def verify_content_report(chunks,expected,*,max_bytes=104857600,max_chunks=100000):
    row=manifest_validate(expected);manifest_require_budget({**row,'chunks':0},max_bytes=max_bytes,max_chunks=max_chunks)
    return require_content_match(download_manifest(chunks,max_bytes=max_bytes,max_chunks=max_chunks),row)

def content_manifest_json(manifest):
    import json
    return json.dumps(content_manifest(manifest),sort_keys=True,separators=(',',':'))

def content_verify_file(path,expected,**options):
    return require_content_match(manifest_from_file(path,**options),expected)

def verified_content_write(chunks,expected,write,*,max_bytes=104857600,max_chunks=100000):
    expected=manifest_validate(expected);manifest_require_budget({**expected,'chunks':0},max_bytes=max_bytes,max_chunks=max_chunks)
    if not callable(write): raise TypeError('Expected writer')
    with SpooledTemporaryFile(max_size=1048576,mode='w+b') as stage:
        h=hashlib.sha256();size=count=0
        for chunk in bounded_download(chunks,max_bytes=min(max_bytes,expected['bytes']),max_chunks=max_chunks):
            stage.write(chunk);h.update(chunk);size+=len(chunk);count+=1
        require_content_match({'bytes':size,'chunks':count,'sha256':h.hexdigest()},expected)
        stage.seek(0)
        for chunk in iter(lambda:stage.read(65536),b''): write(chunk)
    return size

def verified_content_atomic(path,chunks,expected,*,max_bytes=104857600,max_chunks=100000,overwrite=False):
    from pathlib import Path
    from tempfile import NamedTemporaryFile
    import os
    if type(overwrite) is not bool: raise ValueError('Invalid overwrite policy')
    target=Path(path);temp=None
    try:
        with NamedTemporaryFile(dir=target.parent,prefix='.content-',delete=False) as stage:
            temp=stage.name;size=verified_content_write(chunks,expected,stage.write,max_bytes=max_bytes,max_chunks=max_chunks)
            stage.flush();os.fsync(stage.fileno())
        if overwrite: os.replace(temp,target);temp=None
        else: os.link(temp,target)
        return size
    finally:
        if temp is not None: os.unlink(temp)

def content_manifest_changes(before,after):
    a,b=map(content_manifest,(before,after))
    return {'size_delta':b['bytes']-a['bytes'],'digest_changed':not hmac.compare_digest(a['sha256'],b['sha256'])}

def require_content_size(manifest,*,size):
    if type(size) is not int or size<0 or content_manifest(manifest)['bytes']!=size: raise ValueError('Content size mismatch')
    return manifest_validate(manifest)
