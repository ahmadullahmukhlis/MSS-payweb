import re

def _size(size):
    if type(size) is not int or not 0<=size<2**63:
        raise ValueError("Invalid resource size")
    return size

def resolve_range(header,size):
    size=_size(size)
    if not isinstance(header,str) or len(header)>128 or not re.fullmatch(r"bytes=[0-9]*-[0-9]*",header):
        raise ValueError("Invalid range")
    a,b=header[6:].split("-")
    if not size or not (a or b):
        raise ValueError("Unsatisfiable range")
    if not a:
        count=int(b)
        if not count:
            raise ValueError("Empty suffix")
        return max(0,size-count),size-1
    start=int(a)
    end=min(int(b),size-1) if b else size-1
    if start>end:
        raise ValueError("Unsatisfiable range")
    return start,end

def range_length(start,end):
    if type(start) is not int or type(end) is not int or not 0<=start<=end:
        raise ValueError("Invalid bounds")
    return end-start+1

def content_range(header,size):
    a,b=resolve_range(header,size)
    return f"bytes {a}-{b}/{size}"

def range_slice(header,size):
    a,b=resolve_range(header,size)
    return slice(a,b+1)

def unsatisfied_range(size):
    return f"bytes */{_size(size)}"
