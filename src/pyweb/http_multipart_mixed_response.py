from dataclasses import dataclass
from starlette.responses import Response
from secrets import token_hex
import re

@dataclass(frozen=True)
class Part:
    identity:str
    media_type:str
    body:bytes

def part_identity(value):
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}",value):raise ValueError("Invalid part identity")
    return value

def part_media_type(value):
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z0-9!#$&^_.+-]+/[A-Za-z0-9!#$&^_.+-]+",value) or len(value)>128:raise ValueError("Invalid media type")
    return value

def make_part(identity,media_type,body):
    if not isinstance(body,bytes):raise TypeError("Expected binary part")
    return Part(part_identity(identity),part_media_type(media_type),body)

def part_inventory(parts,*,maximum=100,max_bytes=16777216):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000 or type(max_bytes) is not int or not 1<=max_bytes<=67108864:raise ValueError("Invalid multipart budget")
    rows=tuple(islice(parts,maximum+1))
    if len(rows)>maximum or any(not isinstance(p,Part) for p in rows):raise ValueError("Invalid parts")
    rows=tuple(make_part(p.identity,p.media_type,p.body) for p in rows)
    if len({p.identity for p in rows})!=len(rows) or sum(len(p.body) for p in rows)>max_bytes:raise ValueError("Duplicate part or budget exceeded")
    return rows

def multipart_boundary(parts):
    rows=tuple(parts)
    for _ in range(10):
        boundary="pyweb-"+token_hex(24)
        if all(boundary.encode() not in p.body for p in rows):return boundary
    raise RuntimeError("Unable to choose boundary")

def part_headers(part):
    part=make_part(part.identity,part.media_type,part.body)
    return f"Content-Type: {part.media_type}\r\nContent-ID: <{part.identity}>\r\nContent-Length: {len(part.body)}\r\n\r\n".encode("ascii")

def multipart_chunks(parts,boundary):
    if not isinstance(boundary,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,70}",boundary):raise ValueError("Invalid boundary")
    marker=("--"+boundary).encode()
    for part in parts:
        if boundary.encode() in part.body:raise ValueError("Boundary collision")
        yield marker+b"\r\n"+part_headers(part)
        yield part.body+b"\r\n"
    yield marker+b"--\r\n"

def multipart_response(parts,**options):
    rows=part_inventory(parts,**options)
    boundary=multipart_boundary(rows)
    body=b"".join(multipart_chunks(rows,boundary))
    return Response(body,media_type=f'multipart/mixed; boundary="{boundary}"',headers={"Cache-Control":"no-store","X-Content-Type-Options":"nosniff"})

def json_part(identity,value):
    import json
    return make_part(identity,"application/json",json.dumps(value,allow_nan=False,separators=(",",":")).encode())

def authorized_multipart(parts,actor,authorize,**options):
    from .orm_tools import sync_call
    rows=part_inventory(parts,**options)
    if actor is None or any(sync_call(authorize,actor,p.identity) is not True for p in rows):raise PermissionError("Document batch denied")
    return multipart_response(rows,**options)

def multipart_wire_size(parts,boundary):
    return sum(len(chunk) for chunk in multipart_chunks(parts,boundary))

def prepare_multipart(parts,*,max_wire_bytes=16777216,**options):
    if type(max_wire_bytes) is not int or not 1<=max_wire_bytes<=100663296:raise ValueError("Invalid wire budget")
    rows=part_inventory(parts,**options)
    boundary=multipart_boundary(rows)
    size=multipart_wire_size(rows,boundary)
    if size>max_wire_bytes:raise ValueError("Multipart wire budget exceeded")
    return rows,boundary,size

def multipart_stream_response(parts,**options):
    from starlette.responses import StreamingResponse
    rows,boundary,size=prepare_multipart(parts,**options)
    return StreamingResponse(multipart_chunks(rows,boundary),media_type=f'multipart/mixed; boundary="{boundary}"',headers={"Content-Length":str(size),"Cache-Control":"no-store","X-Content-Type-Options":"nosniff"})

def multipart_manifest(parts,**options):
    import hashlib
    return tuple({"identity":p.identity,"media_type":p.media_type,"bytes":len(p.body),"sha256":hashlib.sha256(p.body).hexdigest()} for p in part_inventory(parts,**options))

def multipart_select(parts,identities,**options):
    if not isinstance(identities,(tuple,list)) or len(identities)>1000 or any(not isinstance(k,str) for k in identities) or len(set(identities))!=len(identities):raise ValueError("Invalid selection")
    index={p.identity:p for p in part_inventory(parts,**options)}
    return tuple(index[part_identity(k)] for k in identities)
