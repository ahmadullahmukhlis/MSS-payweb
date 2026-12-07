import re
from dataclasses import dataclass
from urllib.parse import quote

@dataclass(frozen=True)
class ByteRange:
    start:int
    end:int
    @property
    def length(self): return self.end-self.start+1

def parse_range(header,size):
    if type(size) is not int or size<0: raise ValueError("Invalid size")
    match=re.fullmatch(r"bytes=(\d*)-(\d*)",header.strip())
    if not match or size==0: raise ValueError("Unsupported or unsatisfiable range")
    a,b=match.groups()
    if not a:
        if not b or int(b)==0: raise ValueError("Invalid suffix")
        return ByteRange(max(0,size-int(b)),size-1)
    start=int(a);end=min(int(b),size-1) if b else size-1
    if start>end: raise ValueError("Unsatisfiable range")
    return ByteRange(start,end)

def content_range(span,size):
    if not 0<=span.start<=span.end<size: raise ValueError("Invalid range")
    return f"bytes {span.start}-{span.end}/{size}"

def unsatisfied_range(size):
    if type(size) is not int or size<0: raise ValueError("Invalid size")
    return f"bytes */{size}"

def range_headers(span,size):
    return {"Content-Range":content_range(span,size),"Content-Length":str(span.length),"Accept-Ranges":"bytes"}

def full_headers(size):
    if type(size) is not int or size<0: raise ValueError("Invalid size")
    return {"Content-Length":str(size),"Accept-Ranges":"bytes"}

def slice_bytes(data,span):
    if not 0<=span.start<=span.end<len(data): raise ValueError("Invalid range")
    return data[span.start:span.end+1]

def stream_range(stream,span,chunk_size=65536):
    if type(chunk_size) is not int or not 1<=chunk_size<=1048576 or span.start<0 or span.end<span.start: raise ValueError("Invalid range")
    stream.seek(span.start);remaining=span.length
    while remaining:
        block=stream.read(min(remaining,chunk_size))
        if not block: raise EOFError("Unexpected end")
        remaining-=len(block)
        yield block

def disposition(filename,inline=False):
    if not filename or any(ord(c)<32 or ord(c)==127 for c in filename) or "/" in filename or "\\" in filename: raise ValueError("Invalid filename")
    safe="".join(c if 32<=ord(c)<127 and c!='"' else "_" for c in filename)
    return ("inline" if inline else "attachment")+'; filename="'+safe+'"; filename*=UTF-8\'\''+quote(filename,safe="")

def if_range_matches(header,tag):
    return bool(tag and not tag.startswith("W/") and header==tag and tag.startswith('"'))

def range_decision(header,size,*,if_range=None,tag=None):
    if not header or (if_range is not None and not if_range_matches(if_range,tag)): return 200,None
    try:return 206,parse_range(header,size)
    except ValueError:return 416,None

def content_length_matches(headers,size):
    value=headers.get("Content-Length")
    return isinstance(value,str) and value.isascii() and value.isdigit() and int(value)==size

def head_metadata(headers):
    return {k:v for k,v in headers.items() if k.lower() not in {"transfer-encoding","trailer"}}
