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

def validate_range(start,end,*,chunk_size=65536):
    if type(start) is not int or type(end) is not int or not 0<=start<=end<2**63 or type(chunk_size) is not int or not 1<=chunk_size<=1048576:raise ValueError("Invalid byte range")
    return start,end

def range_length(start,end):
    start,end=validate_range(start,end)
    return end-start+1

def object_size(storage,name):
    with storage.open_read(name) as stream:
        stream.seek(0,2)
        return stream.tell()

def suffix_range(size,length):
    if type(size) is not int or size<1 or type(length) is not int or length<1:raise ValueError("Invalid suffix")
    return max(0,size-length),size-1

def range_report(storage,name,start,end):
    length=range_length(start,end);size=object_size(storage,name)
    if end>=size:raise ValueError("Range outside object")
    return {"start":start,"end":end,"bytes":length,"size":size}

def collect_range(storage,name,start,end,*,max_bytes=1048576,chunk_size=65536):
    if type(max_bytes) is not int or max_bytes<0 or range_length(start,end)>max_bytes:raise ValueError("Range exceeds budget")
    return b"".join(read_range(storage,name,start,end,chunk_size=chunk_size,max_bytes=max_bytes))

def read_suffix(storage,name,length,*,max_bytes=1048576):
    start,end=suffix_range(object_size(storage,name),length)
    return collect_range(storage,name,start,end,max_bytes=max_bytes)

def validate_ranges(ranges,*,max_bytes=1048576):
    if not isinstance(ranges,(list,tuple)) or not 1<=len(ranges)<=100 or type(max_bytes) is not int or max_bytes<0:raise ValueError("Invalid range selection")
    result=tuple(validate_range(*span) for span in ranges)
    if sum(range_length(*span) for span in result)>max_bytes:raise ValueError("Range budget exceeded")
    return result

def collect_ranges(storage,name,ranges,*,max_bytes=1048576):
    spans=validate_ranges(ranges,max_bytes=max_bytes)
    return tuple(collect_range(storage,name,*span,max_bytes=max_bytes) for span in spans)

def range_digest(storage,name,start,end,*,max_bytes=1048576,chunk_size=65536):
    import hashlib
    return hashlib.sha256(collect_range(storage,name,start,end,max_bytes=max_bytes,chunk_size=chunk_size)).hexdigest()

def range_plan(size,start,end):
    validate_range(start,end)
    if type(size) is not int or end>=size:raise ValueError("Range outside object")
    return {"start":start,"end":end,"length":end-start+1,"size":size}

def suffix_plan(size,length):
    if type(size) is not int or type(length) is not int or size<1 or length<1:raise ValueError("Invalid suffix")
    return range_plan(size,max(0,size-length),size-1)

def range_windows(start,end,*,window=65536):
    validate_range(start,end,chunk_size=window)
    for offset in range(start,end+1,window):
        yield offset,min(end,offset+window-1)

def authorized_range(storage,name,start,end,*,actor,authorize,**limits):
    if actor is None or not callable(authorize) or authorize(actor,name,start,end) is not True:raise PermissionError("Range denied")
    return collect_range(storage,name,start,end,**limits)


