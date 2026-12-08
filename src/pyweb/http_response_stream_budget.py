def bounded_chunks(chunks,*,max_bytes):
    if type(max_bytes) is not int or max_bytes<0:raise ValueError("Invalid byte budget")
    total=0
    for chunk in chunks:
        if not isinstance(chunk,bytes):raise TypeError("Expected bytes")
        total+=len(chunk)
        if total>max_bytes:raise ValueError("Stream byte budget exceeded")
        yield chunk

async def bounded_async_chunks(chunks,*,max_bytes):
    if type(max_bytes) is not int or max_bytes<0:raise ValueError("Invalid byte budget")
    total=0
    async for chunk in chunks:
        if not isinstance(chunk,bytes):raise TypeError("Expected bytes")
        total+=len(chunk)
        if total>max_bytes:raise ValueError("Stream byte budget exceeded")
        yield chunk
