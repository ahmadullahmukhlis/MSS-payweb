from starlette.responses import StreamingResponse
from urllib.parse import quote

def download_response(storage,name,*,authorize,actor,max_bytes=10485760,chunk_size=65536,filename=None):
    from fastapi import HTTPException
    if type(max_bytes) is not int or not 0<=max_bytes<=64*1024*1024 or type(chunk_size) is not int or not 1<=chunk_size<=1048576 or not callable(authorize):raise ValueError("Invalid limits")
    if authorize(actor,name) is not True:raise HTTPException(404,"File unavailable")
    disposition="attachment"
    if filename is not None:
        if not isinstance(filename,str) or not 1<=len(filename)<=255 or filename in (".","..") or any(ord(c)<32 or ord(c)==127 or c=="/" or c==chr(92) for c in filename):raise ValueError("Invalid filename")
        disposition+="; filename*=UTF-8''"+quote(filename,safe="")
    if not storage.exists(name):raise HTTPException(404,"File unavailable")
    raw=bytearray()
    try:
        with storage.open_read(name) as stream:
            while True:
                part=stream.read(min(chunk_size,max_bytes-len(raw)+1))
                if not isinstance(part,bytes):raise TypeError("Expected binary stream")
                if not part:break
                raw.extend(part)
                if len(raw)>max_bytes:raise HTTPException(413,"File exceeds download limit")
    except FileNotFoundError:raise HTTPException(404,"File unavailable") from None
    def chunks():
        for offset in range(0,len(raw),chunk_size):yield bytes(raw[offset:offset+chunk_size])
    return StreamingResponse(chunks(),media_type="application/octet-stream",headers={"Content-Disposition":disposition,"Content-Length":str(len(raw)),"Cache-Control":"private, no-store","X-Content-Type-Options":"nosniff"})

def validate_download_limits(max_bytes,chunk_size):
    if type(max_bytes) is not int or not 0<=max_bytes<=16777216 or type(chunk_size) is not int or not 1<=chunk_size<=1048576:raise ValueError("Invalid download limits")
    return max_bytes,chunk_size

def read_snapshot(storage,name,*,actor,authorize,max_bytes=1048576):
    from fastapi import HTTPException
    validate_download_limits(max_bytes,65536)
    if actor is None or not callable(authorize) or authorize(actor,name) is not True:raise HTTPException(404,"File unavailable")
    raw=bytearray()
    try:
        with storage.open_read(name) as stream:
            while True:
                size=min(65536,max_bytes-len(raw)+1)
                part=stream.read(size)
                if not isinstance(part,bytes) or len(part)>size:raise TypeError("Invalid binary stream")
                if not part:break
                raw.extend(part)
                if len(raw)>max_bytes:raise HTTPException(413,"File exceeds download limit")
    except FileNotFoundError:raise HTTPException(404,"File unavailable") from None
    return bytes(raw)

def snapshot_manifest(raw):
    import hashlib
    if not isinstance(raw,bytes):raise TypeError("Binary snapshot required")
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}

def verify_snapshot(raw,expected):
    import hmac
    if not isinstance(expected,str) or len(expected)!=64 or any(c not in "0123456789abcdef" for c in expected):raise ValueError("Invalid digest")
    return hmac.compare_digest(snapshot_manifest(raw)["sha256"],expected)

def snapshot_chunks(raw,*,chunk_size=65536):
    validate_download_limits(len(raw),chunk_size)
    if not isinstance(raw,bytes):raise TypeError("Binary snapshot required")
    for start in range(0,len(raw),chunk_size):yield raw[start:start+chunk_size]

def snapshot_headers(raw):
    import base64,hashlib
    manifest=snapshot_manifest(raw)
    digest=base64.b64encode(hashlib.sha256(raw).digest()).decode("ascii")
    return {"Content-Disposition":"attachment","Content-Length":str(manifest["bytes"]),"Content-Digest":"sha-256=:"+digest+":","Cache-Control":"private, no-store","X-Content-Type-Options":"nosniff"}

def snapshot_response(raw,*,chunk_size=65536):
    validate_download_limits(len(raw),chunk_size)
    return StreamingResponse(snapshot_chunks(raw,chunk_size=chunk_size),media_type="application/octet-stream",headers=snapshot_headers(raw))

def download_checked(storage,name,*,actor,authorize,max_bytes=1048576,chunk_size=65536):
    validate_download_limits(max_bytes,chunk_size)
    return snapshot_response(read_snapshot(storage,name,actor=actor,authorize=authorize,max_bytes=max_bytes),chunk_size=chunk_size)

def download_verified(storage,name,expected,*,actor,authorize,max_bytes=1048576,chunk_size=65536):
    validate_download_limits(max_bytes,chunk_size)
    raw=read_snapshot(storage,name,actor=actor,authorize=authorize,max_bytes=max_bytes)
    if not verify_snapshot(raw,expected):raise ValueError("Snapshot integrity mismatch")
    return snapshot_response(raw,chunk_size=chunk_size)

def download_report(storage,name,*,actor,authorize,max_bytes=1048576):
    return snapshot_manifest(read_snapshot(storage,name,actor=actor,authorize=authorize,max_bytes=max_bytes))
