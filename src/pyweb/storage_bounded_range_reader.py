def read_range(storage,name,start,end,*,chunk_size=65536):
    if type(start) is not int or type(end) is not int or not 0<=start<=end or type(chunk_size) is not int or not 1<=chunk_size<=1048576:raise ValueError("Invalid byte range")
    with storage.open_read(name) as stream:
        stream.seek(0,2)
        size=stream.tell()
        if end>=size:raise ValueError("Range outside object")
        stream.seek(start)
        remaining=end-start+1
        while remaining:
            chunk=stream.read(min(remaining,chunk_size))
            if not chunk:raise IOError("Object truncated during read")
            remaining-=len(chunk)
            yield chunk
