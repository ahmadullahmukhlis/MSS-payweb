from starlette.responses import StreamingResponse

def download_response(storage,name,*,authorize,actor,max_bytes=10485760,chunk_size=65536):
    from fastapi import HTTPException
    if type(max_bytes) is not int or max_bytes<0 or type(chunk_size) is not int or not 1<=chunk_size<=1048576:raise ValueError("Invalid limits")
    if authorize(actor,name) is not True:raise HTTPException(404,"File unavailable")
    if not storage.exists(name):raise HTTPException(404,"File unavailable")
    # Read the bounded snapshot before headers so over-limit errors are atomic.
    with storage.open_read(name) as stream:raw=stream.read(max_bytes+1)
    if len(raw)>max_bytes:raise HTTPException(413,"File exceeds download limit")
    def chunks():
        for offset in range(0,len(raw),chunk_size):yield raw[offset:offset+chunk_size]
    return StreamingResponse(chunks(),media_type="application/octet-stream",headers={"Content-Disposition":"attachment","Content-Length":str(len(raw)),"Cache-Control":"private, no-store","X-Content-Type-Options":"nosniff"})

def validate_download_limits(max_bytes,chunk_size):
    if type(max_bytes) is not int or not 0<=max_bytes<=16777216 or type(chunk_size) is not int or not 1<=chunk_size<=1048576:raise ValueError("Invalid download limits")
    return max_bytes,chunk_size

def read_snapshot(storage,name,*,actor,authorize,max_bytes=1048576):
    from fastapi import HTTPException
    validate_download_limits(max_bytes,65536)
    if actor is None or not callable(authorize) or authorize(actor,name) is not True:raise HTTPException(404,"File unavailable")
    try:
        with storage.open_read(name) as stream:raw=stream.read(max_bytes+1)
    except FileNotFoundError:raise HTTPException(404,"File unavailable") from None
    if not isinstance(raw,bytes):raise TypeError("Binary storage required")
    if len(raw)>max_bytes:raise HTTPException(413,"File exceeds download limit")
    return raw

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
