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
    if type(length) is not int or length<1 or type(max_bytes) is not int or max_bytes<1:
        raise ValueError("Invalid suffix policy")
    with storage.open_read(name) as stream:
        stream.seek(0,2)
        start,end=suffix_range(stream.tell(),length)
        spans=validate_ranges([(start,end)],max_bytes=max_bytes)
        return _collect_open_ranges(stream,spans)[0]

def validate_ranges(ranges,*,max_bytes=1048576):
    if not isinstance(ranges,(list,tuple)) or not 1<=len(ranges)<=100 or type(max_bytes) is not int or max_bytes<0:raise ValueError("Invalid range selection")
    result=tuple(validate_range(*span) for span in ranges)
    if sum(range_length(*span) for span in result)>max_bytes:raise ValueError("Range budget exceeded")
    return result

def collect_ranges(storage,name,ranges,*,max_bytes=1048576):
    spans=validate_ranges(ranges,max_bytes=max_bytes)
    return range_collect_snapshot(storage,name,spans,max_bytes=max_bytes)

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


def merge_ranges(ranges,*,max_bytes=1048576):
    rows=sorted(validate_ranges(ranges,max_bytes=max_bytes));result=[]
    for start,end in rows:
        if result and start<=result[-1][1]+1:result[-1]=(result[-1][0],max(end,result[-1][1]))
        else:result.append((start,end))
    return tuple(result)


def range_intersection(left,right):
    a,b=validate_range(*left);c,d=validate_range(*right)
    return (max(a,c),min(b,d)) if max(a,c)<=min(b,d) else None


def range_complement(size,ranges,*,max_bytes=1048576):
    if type(size) is not int or not 1<=size<2**63:raise ValueError('Invalid size')
    rows=merge_ranges(ranges,max_bytes=max_bytes);result=[];cursor=0
    for start,end in rows:
        if end>=size:raise ValueError('Range outside object')
        if cursor<start:result.append((cursor,start-1))
        cursor=end+1
    if cursor<size:result.append((cursor,size-1))
    return tuple(result)


def range_coverage(size,ranges,*,max_bytes=1048576):
    missing=range_complement(size,ranges,max_bytes=max_bytes)
    return size-sum(range_length(*v) for v in missing)


def range_content_header(size,start,end):
    row=range_plan(size,start,end)
    return f"bytes {row['start']}-{row['end']}/{row['size']}"


def range_read_response(storage,name,start,end,*,actor,authorize,media_type='application/octet-stream',max_bytes=1048576):
    from starlette.responses import Response
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor,name,start,end) is not True:raise PermissionError('Read denied')
    with storage.open_read(name) as stream:
        stream.seek(0,2);size=stream.tell();validate_range(start,end)
        if type(max_bytes) is not int or not 1<=max_bytes<=16777216 or end>=size or range_length(start,end)>max_bytes:raise ValueError('Range exceeds bounds')
        stream.seek(start);data=stream.read(range_length(start,end))
        if not isinstance(data,bytes) or len(data)!=range_length(start,end):raise IOError('Truncated read')
    return Response(data,status_code=206,media_type=media_type,headers={'Content-Range':range_content_header(size,start,end),'Accept-Ranges':'bytes','Cache-Control':'no-store'})


def range_read_joined(storage,name,ranges,*,max_bytes=1048576):
    return b''.join(collect_ranges(storage,name,ranges,max_bytes=max_bytes))


def range_verify_digest(storage,name,start,end,expected,*,max_bytes=1048576):
    import hmac,re
    if not isinstance(expected,str) or not re.fullmatch(r'[0-9a-f]{64}',expected):raise ValueError('Invalid digest')
    return hmac.compare_digest(range_digest(storage,name,start,end,max_bytes=max_bytes),expected)


def range_read_verified(storage,name,start,end,expected,*,max_bytes=1048576):
    import hashlib,hmac,re
    if not isinstance(expected,str) or not re.fullmatch(r'[0-9a-f]{64}',expected):raise ValueError('Invalid digest')
    raw=collect_range(storage,name,start,end,max_bytes=max_bytes)
    if not hmac.compare_digest(hashlib.sha256(raw).hexdigest(),expected):raise ValueError('Integrity mismatch')
    return raw


def range_batch_report(size,ranges,*,max_bytes=1048576):
    rows=validate_ranges(ranges,max_bytes=max_bytes);covered=range_coverage(size,rows,max_bytes=max_bytes)
    return {'requested':sum(range_length(*v) for v in rows),'covered':covered,'size':size}

def range_plan_many(size,ranges,*,max_bytes=1048576):
    spans=validate_ranges(ranges,max_bytes=max_bytes)
    return tuple(range_plan(size,*span) for span in spans)

def range_require_disjoint(ranges,*,max_bytes=1048576):
    spans=sorted(validate_ranges(ranges,max_bytes=max_bytes))
    if any(a[1]>=b[0] for a,b in zip(spans,spans[1:])): raise ValueError('Overlapping ranges')
    return tuple(spans)

def _collect_open_ranges(stream,spans):
    result=[]
    for start,end in spans:
        stream.seek(start)
        length=range_length(start,end)
        data=bytearray()
        while len(data)<length:
            n=min(65536,length-len(data))
            chunk=stream.read(n)
            if not isinstance(chunk,bytes) or not 1<=len(chunk)<=n:
                raise IOError("Truncated read")
            data.extend(chunk)
        result.append(bytes(data))
    return tuple(result)


def range_collect_snapshot(storage,name,ranges,*,max_bytes=1048576,expected_size=None):
    spans=validate_ranges(ranges,max_bytes=max_bytes)
    if expected_size is not None and (type(expected_size) is not int or not 1<=expected_size<2**63):
        raise ValueError("Invalid expected size")
    with storage.open_read(name) as stream:
        stream.seek(0,2)
        size=stream.tell()
        if expected_size is not None and size!=expected_size:
            raise ValueError("Object size changed")
        range_plan_many(size,spans,max_bytes=max_bytes)
        return _collect_open_ranges(stream,spans)

def range_authorized_snapshot(storage,name,ranges,*,actor,authorize,max_bytes=1048576):
    from .orm_tools import sync_call
    spans=validate_ranges(ranges,max_bytes=max_bytes)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,name,*span) is not True for span in spans): raise PermissionError('Read denied')
    return range_collect_snapshot(storage,name,spans,max_bytes=max_bytes)

def range_snapshot_manifest(storage,name,ranges,*,max_bytes=1048576):
    import hashlib
    spans=validate_ranges(ranges,max_bytes=max_bytes);rows=range_collect_snapshot(storage,name,spans,max_bytes=max_bytes)
    return tuple({'start':a,'end':b,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()} for (a,b),raw in zip(spans,rows))

def range_require_full_coverage(size,ranges,*,max_bytes=1048576):
    spans=range_require_disjoint(ranges,max_bytes=max_bytes)
    if range_coverage(size,spans,max_bytes=max_bytes)!=size: raise ValueError('Incomplete coverage')
    return spans

def range_reassemble(storage,name,ranges,*,size,max_bytes=1048576):
    spans=range_require_full_coverage(size,ranges,max_bytes=max_bytes)
    return b''.join(range_collect_snapshot(storage,name,spans,max_bytes=max_bytes,expected_size=size))

def range_split_plan(size,*,chunk_size=65536,max_ranges=100):
    if type(size) is not int or not 1<=size<2**63 or type(max_ranges) is not int or not 1<=max_ranges<=100: raise ValueError('Invalid split')
    validate_range(0,size-1,chunk_size=chunk_size)
    if (size+chunk_size-1)//chunk_size>max_ranges: raise ValueError('Too many ranges')
    return tuple(range_windows(0,size-1,window=chunk_size))

def range_snapshot_verified(storage,name,ranges,digests,*,max_bytes=1048576,expected_size=None):
    import hashlib,hmac,re
    spans=validate_ranges(ranges,max_bytes=max_bytes)
    if not isinstance(digests,(list,tuple)) or len(digests)!=len(spans) or any(not isinstance(v,str) or not re.fullmatch(r'[0-9a-f]{64}',v) for v in digests): raise ValueError('Invalid digest inventory')
    rows=range_collect_snapshot(storage,name,spans,max_bytes=max_bytes,expected_size=expected_size)
    if any(not hmac.compare_digest(hashlib.sha256(v).hexdigest(),d) for v,d in zip(rows,digests)): raise ValueError('Integrity mismatch')
    return rows

def range_plan_overhead(size,ranges,*,max_bytes=1048576):
    row=range_batch_report(size,ranges,max_bytes=max_bytes)
    return {**row,'duplicate_bytes':row['requested']-row['covered'],'missing_bytes':size-row['covered']}

def range_checkpoint(size,ranges,*,max_bytes=1048576):
    rows=range_require_full_coverage(size,ranges,max_bytes=max_bytes)
    return {'size':size,'ranges':rows,'completed':()}

def range_checkpoint_validate(document,*,max_bytes=1048576):
    if not isinstance(document,dict) or set(document)!={'size','ranges','completed'}:raise ValueError('Invalid checkpoint')
    row=range_checkpoint(document['size'],document['ranges'],max_bytes=max_bytes)
    done=document['completed']
    if not isinstance(done,(tuple,list)) or len(done)>len(row['ranges']) or any(type(i) is not int or not 0<=i<len(row['ranges']) for i in done) or len(set(done))!=len(done):raise ValueError('Invalid completed ranges')
    return {**row,'completed':tuple(sorted(done))}

def range_checkpoint_pending(document,**limits):
    row=range_checkpoint_validate(document,**limits)
    return tuple((i,v) for i,v in enumerate(row['ranges']) if i not in row['completed'])

def range_checkpoint_ack(document,index,**limits):
    row=range_checkpoint_validate(document,**limits)
    if type(index) is not int or not 0<=index<len(row['ranges']):raise ValueError('Unknown range')
    return {**row,'completed':tuple(sorted(set(row['completed'])|{index}))}

def range_checkpoint_report(document,**limits):
    row=range_checkpoint_validate(document,**limits);done=sum(range_length(*row['ranges'][i]) for i in row['completed'])
    return {'bytes':done,'remaining':row['size']-done,'complete':done==row['size']}

def range_checkpoint_merge(left,right,**limits):
    a,b=(range_checkpoint_validate(v,**limits) for v in (left,right))
    if (a['size'],a['ranges'])!=(b['size'],b['ranges']):raise ValueError('Range plan mismatch')
    return {**a,'completed':tuple(sorted(set(a['completed'])|set(b['completed'])))}

def range_checkpoint_digest(document,**limits):
    import json,hashlib
    return hashlib.sha256(json.dumps(range_checkpoint_validate(document,**limits),sort_keys=True).encode()).hexdigest()

def range_checkpoint_verify(document,digest,**limits):
    import hmac
    if not isinstance(digest,str) or not hmac.compare_digest(range_checkpoint_digest(document,**limits),digest):raise ValueError('Checkpoint mismatch')
    return range_checkpoint_validate(document,**limits)

def range_checkpoint_read(storage,name,document,digests,*,actor,authorize,max_bytes=1048576):
    from .orm_tools import sync_call
    row=range_checkpoint_validate(document,max_bytes=max_bytes);pending=range_checkpoint_pending(row,max_bytes=max_bytes)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,name,*v) is not True for _,v in pending):raise PermissionError('Read denied')
    if not pending:
        if object_size(storage,name)!=row['size']:raise ValueError('Object size changed')
        return ()
    if not isinstance(digests,(list,tuple)) or len(digests)!=len(row['ranges']):raise ValueError('Invalid digests')
    data=range_snapshot_verified(storage,name,[v for _,v in pending],[digests[i] for i,_ in pending],max_bytes=max_bytes,expected_size=row['size'])
    return tuple((i,v) for (i,_),v in zip(pending,data))

def range_checkpoint_require_complete(document,**limits):
    report=range_checkpoint_report(document,**limits)
    if not report['complete']:raise ValueError('Incomplete read')
    return report
