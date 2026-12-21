import re
def resolve_byte_range(value, size):
    if type(size) is not int or size<0 or not isinstance(value,str) or len(value)>100:
        raise ValueError("Invalid range")
    match=re.fullmatch(r"bytes=([0-9]*)-([0-9]*)",value)
    if not match or not any(match.groups()):
        raise ValueError("Expected single byte range")
    left,right=match.groups()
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
