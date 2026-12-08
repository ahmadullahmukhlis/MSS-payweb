from pathlib import PurePosixPath
from starlette.responses import StreamingResponse

def private_download(storage,name,actor,authorize,*,filename=None):
    if authorize(actor,name) is not True:raise PermissionError("Download denied")
    filename=filename or PurePosixPath(name).name
    if not isinstance(filename,str) or not filename or any(ord(c)<32 or c in '/\\' for c in filename):raise ValueError("Invalid filename")
    from urllib.parse import quote
    def chunks():
        with storage.open_read(name) as stream:
            yield from iter(lambda:stream.read(65536),b"")
    return StreamingResponse(chunks(),media_type="application/octet-stream",headers={"Content-Disposition":"attachment; filename*=UTF-8''"+quote(filename,safe=""),"Cache-Control":"private, no-store","X-Content-Type-Options":"nosniff"})
