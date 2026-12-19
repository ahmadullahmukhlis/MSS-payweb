def read_range(storage,name,start,end,*,chunk_size=65536,max_bytes=None):
    if type(start) is not int or type(end) is not int or not 0<=start<=end<2**63 or type(chunk_size) is not int or not 1<=chunk_size<=1048576 or (max_bytes is not None and (type(max_bytes) is not int or not 1<=max_bytes<2**63)): raise ValueError("Invalid byte range")
    if max_bytes is not None and end-start+1>max_bytes: raise ValueError("Range exceeds budget")
    with storage.open_read(name) as stream:
        stream.seek(0,2)
        size=stream.tell()
        if end>=size: raise ValueError("Range outside object")
        stream.seek(start)
        remaining=end-start+1
        while remaining:
            requested=min(remaining,chunk_size)
            chunk=stream.read(requested)
            if not isinstance(chunk,bytes) or not 1<=len(chunk)<=requested: raise IOError("Invalid or truncated object read")
            remaining-=len(chunk)
            yield chunk
