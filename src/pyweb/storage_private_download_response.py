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
