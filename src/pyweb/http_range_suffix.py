import re
def resolve_byte_range(value, size):
    if type(size) is not int or not 0<=size<2**63 or not isinstance(value,str) or len(value)>100:
        raise ValueError("Invalid range")
    match=re.fullmatch(r"bytes=([0-9]*)-([0-9]*)",value)
    if not match or not any(match.groups()):
        raise ValueError("Expected single byte range")
    left,right=match.groups()
    if any(part and (len(part)>19 or int(part)>=2**63) for part in (left,right)):
        raise ValueError("Invalid byte offset")
    if size==0: return None
    if not left:
        length=int(right)
        return (max(0,size-length),size-1) if length else None
    start=int(left)
    end=min(int(right),size-1) if right else size-1
    return (start,end) if start<=end and start<size else None

def require_range(value,size):
    result=resolve_byte_range(value,size)
    if result is None: raise ValueError('Unsatisfiable range')
    return result

def range_header(start,end=None):
    if type(start) is not int or not 0<=start<2**63 or (end is not None and (type(end) is not int or not start<=end<2**63)): raise ValueError('Invalid range')
    return f'bytes={start}-'+('' if end is None else str(end))

def suffix_header(length):
    if type(length) is not int or not 1<=length<2**63: raise ValueError('Invalid suffix length')
    return f'bytes=-{length}'

def content_range_header(start,end,size):
    if any(type(v) is not int for v in (start,end,size)) or not 0<=start<=end<size<2**63: raise ValueError('Invalid content range')
    return f'bytes {start}-{end}/{size}'

def unsatisfied_header(size):
    if type(size) is not int or not 0<=size<2**63: raise ValueError('Invalid size')
    return f'bytes */{size}'

def range_length(value,size):
    a,b=require_range(value,size)
    return b-a+1

def range_plan(value,size,*,maximum=1048576):
    if type(maximum) is not int or maximum<1: raise ValueError('Invalid range budget')
    a,b=require_range(value,size)
    if b-a+1>maximum: raise ValueError('Range exceeds budget')
    return {'start':a,'end':b,'length':b-a+1,'content_range':content_range_header(a,b,size)}

def range_bytes(data,value,*,maximum=1048576):
    if not isinstance(data,bytes): raise TypeError('Expected bytes')
    plan=range_plan(value,len(data),maximum=maximum)
    return data[plan['start']:plan['end']+1]

def parse_content_range(value):
    if not isinstance(value,str) or len(value)>100: raise ValueError('Invalid content range')
    m=re.fullmatch(r'bytes ([0-9]+)-([0-9]+)/([0-9]+)',value)
    if not m: raise ValueError('Invalid content range')
    a,b,size=map(int,m.groups());content_range_header(a,b,size)
    return a,b,size

def validate_range_response(value,body,*,expected_size=None):
    if not isinstance(body,bytes): raise TypeError('Expected bytes')
    a,b,size=parse_content_range(value)
    if len(body)!=b-a+1 or (expected_size is not None and (type(expected_size) is not int or expected_size!=size)): raise ValueError('Range response mismatch')
    return body

def range_from_headers(values,size):
    from itertools import islice
    if isinstance(values,(str,bytes)): raise ValueError("Expected header inventory")
    rows=tuple(islice(values,2))
    if len(rows)>1: raise ValueError("Ambiguous Range header")
    return resolve_byte_range(rows[0],size) if rows else None

def range_from_scope(scope,size):
    from itertools import islice
    rows=tuple(islice(scope.get("headers",()),1001))
    if len(rows)>1000: raise ValueError("Header budget exceeded")
    return range_from_headers((v.decode("ascii") for k,v in rows if k.lower()==b"range"),size)

def range_response_headers(value,size,*,maximum=1048576):
    plan=range_plan(value,size,maximum=maximum)
    return {"Content-Range":plan["content_range"],"Content-Length":str(plan["length"]),"Accept-Ranges":"bytes"}

def unsatisfied_response(size):
    from starlette.responses import Response
    return Response(status_code=416,headers={"Content-Range":unsatisfied_header(size),"Accept-Ranges":"bytes"})

def partial_bytes_response(data,value,*,media_type="application/octet-stream",maximum=1048576):
    from starlette.responses import Response
    if not isinstance(data,bytes): raise TypeError("Expected bytes")
    if resolve_byte_range(value,len(data)) is None: return unsatisfied_response(len(data))
    return Response(range_bytes(data,value,maximum=maximum),status_code=206,media_type=media_type,headers=range_response_headers(value,len(data),maximum=maximum))

def range_file_bytes(path,value,*,maximum=1048576):
    import os
    with open(path,"rb") as f:
        size=os.fstat(f.fileno()).st_size
        plan=range_plan(value,size,maximum=maximum)
        f.seek(plan["start"])
        data=f.read(plan["length"])
        if len(data)!=plan["length"]: raise ValueError("File range truncated")
        return data

def range_request_plan(value,size,*,maximum=1048576):
    if value is None:
        if type(size) is not int or not 0<=size<2**63: raise ValueError("Invalid representation size")
        return {"status":200,"headers":{"Content-Length":str(size),"Accept-Ranges":"bytes"}}
    if resolve_byte_range(value,size) is None: return {"status":416,"headers":{"Content-Range":unsatisfied_header(size),"Accept-Ranges":"bytes"}}
    return {"status":206,"headers":range_response_headers(value,size,maximum=maximum)}

def range_offset_length(value,size):
    a,b=require_range(value,size)
    return a,b-a+1

def range_is_complete(value,size):
    result=resolve_byte_range(value,size)
    return result is not None and result==(0,size-1)

def range_matches_request(request_header,content_range,body,size):
    expected=require_range(request_header,size)
    start,end,total=parse_content_range(content_range)
    if (start,end)!=expected or total!=size: raise ValueError("Unexpected content range")
    return validate_range_response(content_range,body,expected_size=size)
