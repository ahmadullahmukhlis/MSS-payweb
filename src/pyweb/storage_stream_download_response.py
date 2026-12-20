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
