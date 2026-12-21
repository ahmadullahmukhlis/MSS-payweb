import hashlib
import hmac
import tempfile
from pathlib import Path

def ingest(stream,storage,key,scan,*,max_bytes=10485760,expected_sha256=None):
    if type(max_bytes) is not int or not 1<=max_bytes<=1073741824 or not callable(scan):raise ValueError("Invalid ingest policy")
    if expected_sha256 is not None and (not isinstance(expected_sha256,str) or len(expected_sha256)!=64 or any(c not in "0123456789abcdefABCDEF" for c in expected_sha256)):raise ValueError("Invalid expected digest")
    digest=hashlib.sha256()
    size=0
    with tempfile.TemporaryDirectory() as directory:
        path=Path(directory)/"upload"
        with path.open("wb") as target:
            while True:
                chunk=stream.read(65536)
                if not isinstance(chunk,bytes):raise TypeError("Binary upload required")
                if not chunk:break
                size+=len(chunk)
                if size>max_bytes:raise ValueError("Upload too large")
                digest.update(chunk)
                target.write(chunk)
        if expected_sha256 is not None and not hmac.compare_digest(digest.hexdigest(),expected_sha256.lower()):raise ValueError("Upload digest mismatch")
        if scan(path) is not True:raise PermissionError("Upload rejected")
        if path.is_symlink() or not path.is_file():raise ValueError("Upload replaced during scan")
        with path.open("rb") as source:data=source.read(size+1)
        if len(data)!=size or not hmac.compare_digest(hashlib.sha256(data).digest(),digest.digest()):raise ValueError("Upload modified during scan")
        storage.put(key,data)
    return {"bytes":size,"sha256":digest.hexdigest()}

def validate_ingest_limits(max_bytes,chunk_size):
    if type(max_bytes) is not int or not 1<=max_bytes<=16777216 or type(chunk_size) is not int or not 1<=chunk_size<=1048576:raise ValueError("Invalid ingest limits")
    return max_bytes,chunk_size

def stage_upload(stream,path,*,max_bytes=1048576,chunk_size=65536):
    validate_ingest_limits(max_bytes,chunk_size);size=0;digest=hashlib.sha256()
    with Path(path).open("xb") as target:
        while True:
            chunk=stream.read(min(chunk_size,max_bytes-size+1))
            if not isinstance(chunk,bytes):raise TypeError("Binary stream required")
            if not chunk:break
            size+=len(chunk)
            if size>max_bytes:raise ValueError("Upload exceeds budget")
            target.write(chunk);digest.update(chunk)
    return {"bytes":size,"sha256":digest.hexdigest()}

def scan_staged(path,scan):
    if not callable(scan):raise TypeError("Scanner required")
    if scan(Path(path)) is not True:raise PermissionError("Upload rejected")
    return True

def read_staged(path,manifest,*,max_bytes=1048576):
    import hmac
    validate_ingest_limits(max_bytes,65536)
    with Path(path).open("rb") as stream:raw=stream.read(max_bytes+1)
    if len(raw)>max_bytes or len(raw)!=manifest["bytes"] or not hmac.compare_digest(hashlib.sha256(raw).hexdigest(),manifest["sha256"]):raise ValueError("Staged upload changed")
    return raw

from contextlib import contextmanager
@contextmanager
def staged_upload(stream,*,max_bytes=1048576,chunk_size=65536):
    validate_ingest_limits(max_bytes,chunk_size)
    with tempfile.TemporaryDirectory() as directory:
        path=Path(directory)/"upload"
        yield path,stage_upload(stream,path,max_bytes=max_bytes,chunk_size=chunk_size)

def scan_snapshot(stream,scan,*,max_bytes=1048576,chunk_size=65536):
    with staged_upload(stream,max_bytes=max_bytes,chunk_size=chunk_size) as (path,manifest):
        scan_staged(path,scan)
        return read_staged(path,manifest,max_bytes=max_bytes),manifest

def ingest_checked(stream,storage,key,scan,**limits):
    raw,manifest=scan_snapshot(stream,scan,**limits)
    storage.put(key,raw)
    return manifest

def ingest_authorized(stream,storage,key,scan,*,actor,authorize,**limits):
    if actor is None or not callable(authorize) or authorize(actor,key) is not True:raise PermissionError("Upload denied")
    return ingest_checked(stream,storage,key,scan,**limits)

def scan_report(stream,scan,**limits):
    raw,manifest=scan_snapshot(stream,scan,**limits)
    return {**manifest,"accepted":True}

def ingest_expected(stream,storage,key,scan,expected,**limits):
    import hmac
    if not isinstance(expected,str) or len(expected)!=64 or any(c not in "0123456789abcdef" for c in expected):raise ValueError("Invalid checksum")
    raw,manifest=scan_snapshot(stream,scan,**limits)
    if not hmac.compare_digest(expected,manifest["sha256"]):raise ValueError("Unexpected checksum")
    storage.put(key,raw)
    return manifest


def scan_manifest_validate(manifest):
    import re
    if not isinstance(manifest,dict) or set(manifest)!={'bytes','sha256'} or type(manifest['bytes']) is not int or not 0<=manifest['bytes']<=16777216 or not isinstance(manifest['sha256'],str) or not re.fullmatch(r'[0-9a-f]{64}',manifest['sha256']):raise ValueError('Invalid scan manifest')
    return dict(manifest)


def scan_bytes_manifest(data,*,max_bytes=1048576):
    validate_ingest_limits(max_bytes,65536)
    if not isinstance(data,bytes) or len(data)>max_bytes:raise ValueError('Invalid upload')
    return {'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}


def scan_manifest_matches(data,manifest,*,max_bytes=1048576):
    row=scan_manifest_validate(manifest);actual=scan_bytes_manifest(data,max_bytes=max_bytes)
    return row['bytes']==actual['bytes'] and hmac.compare_digest(row['sha256'],actual['sha256'])


def scan_manifest_require(data,manifest,*,max_bytes=1048576):
    if not scan_manifest_matches(data,manifest,max_bytes=max_bytes):raise ValueError('Scan integrity mismatch')
    return data


def scan_all(*scanners):
    from .orm_tools import sync_call
    if not 1<=len(scanners)<=16 or any(not callable(v) for v in scanners):raise ValueError('Invalid scanner chain')
    return lambda path:all(sync_call(v,path) is True for v in scanners)


def scan_with_manifest(stream,scan,expected,**limits):
    row=scan_manifest_validate(expected);data,manifest=scan_snapshot(stream,scan,**limits)
    scan_manifest_require(data,row,max_bytes=limits.get('max_bytes',1048576))
    return data,manifest


def scan_ingest_new(stream,storage,key,scan,*,actor,authorize,**limits):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor,key) is not True:raise PermissionError('Upload denied')
    raw,manifest=scan_snapshot(stream,scan,**limits)
    storage.put_stream(key,[raw],max_bytes=limits.get('max_bytes',1048576),overwrite=False)
    return manifest


def scan_ingest_manifest(stream,storage,key,scan,expected,*,actor,authorize,**limits):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor,key) is not True:raise PermissionError('Upload denied')
    raw,manifest=scan_with_manifest(stream,scan,expected,**limits)
    storage.put_stream(key,[raw],max_bytes=limits.get('max_bytes',1048576),overwrite=False)
    return manifest


def scan_batch_prepare(entries,scan,*,max_total=1048576,max_bytes=1048576):
    from itertools import islice
    validate_ingest_limits(max_total,65536);validate_ingest_limits(max_bytes,65536)
    rows={};used=0
    for name,stream in islice(entries,101):
        if len(rows)>=100 or not isinstance(name,str) or not name or name in rows:raise ValueError('Invalid upload batch')
        remaining=min(max_bytes,max_total-used)
        if remaining<1:raise ValueError('Batch budget exhausted')
        raw,manifest=scan_snapshot(stream,scan,max_bytes=remaining);used+=len(raw);rows[name]=(raw,manifest)
    return rows


def scan_batch_report(entries,scan,**limits):
    rows=scan_batch_prepare(entries,scan,**limits)
    return {'count':len(rows),'bytes':sum(v[1]['bytes'] for v in rows.values()),'manifests':{k:v[1] for k,v in rows.items()}}
