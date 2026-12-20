from pathlib import PurePosixPath
from starlette.responses import StreamingResponse
from urllib.parse import quote

def private_download(storage,name,actor,authorize,*,filename=None,max_bytes=None):
    if not callable(authorize) or (max_bytes is not None and (type(max_bytes) is not int or not 0<=max_bytes<=64*1024*1024)):raise ValueError("Invalid download policy")
    if authorize(actor,name) is not True:raise PermissionError("Download denied")
    filename=PurePosixPath(name).name if filename is None else filename
    if not isinstance(filename,str) or not 1<=len(filename)<=255 or filename in (".","..") or any(ord(c)<32 or ord(c)==127 or c in "/" or c==chr(92) for c in filename):raise ValueError("Invalid filename")
    disposition="attachment; filename*=UTF-8''"+quote(filename,safe="")
    headers={"Content-Disposition":disposition,"Cache-Control":"private, no-store","X-Content-Type-Options":"nosniff"}
    if max_bytes is not None:
        data=bytearray()
        with storage.open_read(name) as stream:
            while True:
                chunk=stream.read(min(65536,max_bytes-len(data)+1))
                if not isinstance(chunk,bytes):raise TypeError("Expected binary stream")
                if not chunk:break
                data.extend(chunk)
                if len(data)>max_bytes:raise ValueError("Download limit exceeded")
        headers["Content-Length"]=str(len(data))
        def chunks():
            for i in range(0,len(data),65536):yield bytes(data[i:i+65536])
    else:
        def chunks():
            with storage.open_read(name) as stream:
                yield from iter(lambda:stream.read(65536),b"")
    return StreamingResponse(chunks(),media_type="application/octet-stream",headers=headers)

def validate_filename(filename):
    if not isinstance(filename,str) or not filename or filename in (".","..") or len(filename.encode("utf-8"))>255 or any(ord(c)<32 or ord(c)==127 or c in "/\\" for c in filename):
        raise ValueError("Invalid filename")
    return filename

def download_filename(name,filename=None):
    return validate_filename(PurePosixPath(name).name if filename is None else filename)

def attachment_header(filename):
    from urllib.parse import quote
    return "attachment; filename*=UTF-8''"+quote(validate_filename(filename),safe="")

def authorize_download(actor,name,authorize):
    if actor is None or not callable(authorize) or authorize(actor,name) is not True:
        raise PermissionError("Download denied")
    return name

def private_headers(filename,*,size=None):
    headers={"Content-Disposition":attachment_header(filename),"Cache-Control":"private, no-store","X-Content-Type-Options":"nosniff"}
    if size is not None:
        if type(size) is not int or size<0:raise ValueError("Invalid size")
        headers["Content-Length"]=str(size)
    return headers

def read_private(storage,name,*,actor,authorize,max_bytes=1048576):
    authorize_download(actor,name,authorize)
    if type(max_bytes) is not int or not 0<=max_bytes<=16777216:raise ValueError("Invalid budget")
    from .storage_verified_read_snapshot import read_snapshot
    return read_snapshot(storage,name,max_bytes=max_bytes)

def private_snapshot_response(storage,name,*,actor,authorize,filename=None,max_bytes=1048576):
    from starlette.responses import Response
    raw=read_private(storage,name,actor=actor,authorize=authorize,max_bytes=max_bytes)
    return Response(raw,media_type="application/octet-stream",headers=private_headers(download_filename(name,filename),size=len(raw)))

def download_metadata(storage,name,*,actor,authorize,max_bytes=1048576):
    import hashlib
    raw=read_private(storage,name,actor=actor,authorize=authorize,max_bytes=max_bytes)
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}

def private_head_response(storage,name,*,actor,authorize,filename=None,max_bytes=1048576):
    from starlette.responses import Response
    raw=read_private(storage,name,actor=actor,authorize=authorize,max_bytes=max_bytes)
    return Response(status_code=200,media_type="application/octet-stream",headers=private_headers(download_filename(name,filename),size=len(raw)))

def assert_private_download(response):
    if response.headers.get("cache-control")!="private, no-store" or response.headers.get("x-content-type-options")!="nosniff" or not response.headers.get("content-disposition","").startswith("attachment;"):
        raise AssertionError("Private attachment policy failed")
    return response
