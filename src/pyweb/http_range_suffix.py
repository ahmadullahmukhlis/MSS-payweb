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
