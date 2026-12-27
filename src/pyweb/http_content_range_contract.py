"""Strict byte Content-Range contracts for resumable transfers."""
import re
from dataclasses import dataclass

_MAX = 2**63-1

def _number(value):
    if type(value) is not int or not 0<=value<=_MAX:
        raise ValueError("Invalid byte offset")
    return value

@dataclass(frozen=True)
class ContentRange:
    start: int | None
    end: int | None
    total: int | None
    def __post_init__(self):
        if self.total is not None: _number(self.total)
        if self.start is None:
            if self.end is not None or self.total is None: raise ValueError("Invalid unsatisfied range")
        else:
            _number(self.start)
            _number(self.end)
            if self.end<self.start or self.total is not None and self.end>=self.total:
                raise ValueError("Invalid range bounds")

def parse_content_range(value):
    if not isinstance(value,str) or len(value)>80: raise ValueError("Invalid Content-Range")
    m=re.fullmatch(r"bytes ([0-9]{1,19})-([0-9]{1,19})/([0-9]{1,19}|\*)",value)
    if m: return ContentRange(int(m[1]),int(m[2]),None if m[3]=="*" else int(m[3]))
    m=re.fullmatch(r"bytes \*/([0-9]{1,19})",value)
    if m: return ContentRange(None,None,int(m[1]))
    raise ValueError("Invalid Content-Range")

def format_content_range(value):
    if not isinstance(value,ContentRange): raise ValueError("Expected ContentRange")
    if value.start is None: return f"bytes */{value.total}"
    return f"bytes {value.start}-{value.end}/{value.total if value.total is not None else '*'}"

def range_length(value):
    return 0 if value.start is None else value.end-value.start+1

def validate_payload_length(value,length):
    if value.start is None or range_length(value)!=_number(length):
        raise ValueError("Payload length mismatch")
    return value

def range_complete(value):
    return value.start==0 and value.total is not None and value.end==value.total-1

def range_remaining(value):
    if value.start is None or value.total is None: return None
    return value.total-value.end-1

def resume_offset(value):
    if value.start is None: raise ValueError("Unsatisfied range")
    return value.end+1

def validate_resume(value,offset):
    if value.start is None or value.start!=_number(offset): raise ValueError("Resume offset mismatch")
    return value

def join_ranges(left,right):
    if left.start is None or right.start is None or left.total!=right.total or left.end+1!=right.start:
        raise ValueError("Noncontiguous ranges")
    return ContentRange(left.start,right.end,left.total)

def unsatisfied_range(total):
    return ContentRange(None,None,total)


def range_transfer_plan(ranges, total, *, maximum=1000):
    """Describe completed byte coverage and missing ranges without writing data."""
    from itertools import islice
    total=_number(total)
    if type(maximum) is not int or not 1<=maximum<=10000:
        raise ValueError("Invalid range budget")
    rows=tuple(islice(ranges,maximum+1))
    if len(rows)>maximum:raise ValueError("Range budget exceeded")
    if any(not isinstance(row,ContentRange) or row.start is None or row.total!=total for row in rows):
        raise ValueError("Expected satisfied ranges for the same resource")
    covered=[]
    for row in sorted(rows,key=lambda row:row.start):
        if covered and row.start<=covered[-1].end:
            raise ValueError("Overlapping transfer ranges")
        if covered and row.start==covered[-1].end+1:
            covered[-1]=join_ranges(covered[-1],row)
        else:
            covered.append(row)
    gaps=[]
    offset=0
    for row in covered:
        if offset<row.start:gaps.append(ContentRange(offset,row.start-1,total))
        offset=row.end+1
    if offset<total:gaps.append(ContentRange(offset,total-1,total))
    received=sum(range_length(row) for row in covered)
    return {"covered":tuple(covered),"missing":tuple(gaps),"received":received,
            "remaining":total-received,"complete":not gaps,
            "resume_at":gaps[0].start if gaps else total}

def content_range_from_headers(headers):
    from itertools import islice
    rows=tuple(islice(headers,1001))
    if len(rows)>1000:raise ValueError("Header budget exceeded")
    values=[v.decode("ascii") for k,v in rows if k.lower()==b"content-range"]
    if len(values)!=1:raise ValueError("Expected one Content-Range")
    return parse_content_range(values[0])

def partial_response_headers(value):
    if value.start is None:raise ValueError("Satisfied range required")
    return {"Content-Range":format_content_range(value),"Content-Length":str(range_length(value))}

def partial_response(body,value,*,media_type="application/octet-stream"):
    from starlette.responses import Response
    if not isinstance(body,bytes):raise TypeError("Expected bytes")
    validate_payload_length(value,len(body))
    return Response(body,status_code=206,media_type=media_type,headers=partial_response_headers(value))

def range_unsatisfied_response(total):
    from starlette.responses import Response
    return Response(status_code=416,headers={"Content-Range":format_content_range(unsatisfied_range(total))})

def validate_partial_response(response,*,offset=None):
    if response.status_code!=206:raise ValueError("Expected partial response")
    value=content_range_from_headers(response.headers.raw)
    validate_payload_length(value,len(response.content))
    if offset is not None:validate_resume(value,offset)
    return value
