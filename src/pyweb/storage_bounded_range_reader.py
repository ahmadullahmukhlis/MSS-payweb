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

def validate_range(start,end,*,chunk_size=65536):
    if type(start) is not int or type(end) is not int or not 0<=start<=end or type(chunk_size) is not int or not 1<=chunk_size<=1048576:raise ValueError("Invalid range")
    return start,end

def range_length(start,end):
    validate_range(start,end)
    return end-start+1

def object_size(storage,name):
    with storage.open_read(name) as stream:
        stream.seek(0,2)
        return stream.tell()

def range_plan(size,start,end):
    validate_range(start,end)
    if type(size) is not int or end>=size:raise ValueError("Range outside object")
    return {"start":start,"end":end,"length":end-start+1,"size":size}

def suffix_range(size,length):
    if type(size) is not int or type(length) is not int or size<1 or length<1:raise ValueError("Invalid suffix")
    return range_plan(size,max(0,size-length),size-1)

def collect_range(storage,name,start,end,*,max_bytes=1048576,chunk_size=65536):
    if type(max_bytes) is not int or not 1<=max_bytes<=16777216 or range_length(start,end)>max_bytes:raise ValueError("Range exceeds budget")
    raw=b"".join(read_range(storage,name,start,end,chunk_size=chunk_size))
    if len(raw)!=range_length(start,end):raise IOError("Range length mismatch")
    return raw

def range_digest(storage,name,start,end,**limits):
    import hashlib
    return hashlib.sha256(collect_range(storage,name,start,end,**limits)).hexdigest()

def range_windows(start,end,*,window=65536):
    validate_range(start,end,chunk_size=window)
    for offset in range(start,end+1,window):
        yield offset,min(end,offset+window-1)

def authorized_range(storage,name,start,end,*,actor,authorize,**limits):
    if actor is None or not callable(authorize) or authorize(actor,name,start,end) is not True:raise PermissionError("Range denied")
    return collect_range(storage,name,start,end,**limits)

def range_report(storage,name,start,end):
    return range_plan(object_size(storage,name),start,end)
