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
