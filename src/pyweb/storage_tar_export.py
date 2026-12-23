"""Bounded uncompressed TAR export. No filesystem extraction is performed."""
import tarfile,io,hashlib
from dataclasses import dataclass
from itertools import islice
from .filesystem_object_key_policy import object_key
from .orm_tools import sync_call

@dataclass(frozen=True)
class TarObject:
    source:str
    name:str

def tar_export_limits(*,maximum_files=100,maximum_bytes=10485760):
    if type(maximum_files) is not int or not 1<=maximum_files<=1000 or type(maximum_bytes) is not int or not 10240<=maximum_bytes<=67108864:raise ValueError("Invalid TAR budget")
    return maximum_files,maximum_bytes

def tar_export_plan(objects,*,maximum_files=100):
    tar_export_limits(maximum_files=maximum_files)
    rows=tuple(islice(objects,maximum_files+1))
    if not 1<=len(rows)<=maximum_files or any(not isinstance(r,TarObject) for r in rows):raise ValueError("Invalid object selection")
    names=set()
    for row in rows:
        object_key(row.source);object_key(row.name)
        if row.name in names or len(row.name.encode("ascii"))>100:raise ValueError("Duplicate or unsupported member name")
        names.add(row.name)
    if any(any("/".join(name.split("/")[:i]) in names for i in range(1,len(name.split("/")))) for name in names):raise ValueError("File and directory conflict")
    return tuple(sorted(rows,key=lambda r:r.name))

def tar_export_authorized(objects,*,actor,authorize,maximum_files=100):
    rows=tar_export_plan(objects,maximum_files=maximum_files)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,r.source) is not True for r in rows):raise PermissionError("Archive denied")
    return rows

def tar_member_header(name,size):
    object_key(name)
    if len(name.encode("ascii"))>100 or type(size) is not int or not 0<=size<=67108864:raise ValueError("Invalid TAR member")
    info=tarfile.TarInfo(name);info.size=size;info.mode=0o600;info.mtime=0
    info.uid=info.gid=0;info.uname=info.gname=""
    return info

def tar_export_size(sizes):
    if not isinstance(sizes,(list,tuple)) or len(sizes)>1000 or any(type(s) is not int or not 0<=s<=67108864 for s in sizes):raise ValueError("Invalid member sizes")
    total=sum(512+((s+511)//512)*512 for s in sizes)+1024
    return ((total+10239)//10240)*10240

def tar_export_bytes(disk,objects,*,actor,authorize,maximum_files=100,maximum_bytes=10485760):
    tar_export_limits(maximum_files=maximum_files,maximum_bytes=maximum_bytes)
    rows=tar_export_authorized(objects,actor=actor,authorize=authorize,maximum_files=maximum_files)
    output=io.BytesIO();sizes=[]
    with tarfile.open(fileobj=output,mode="w",format=tarfile.USTAR_FORMAT) as archive:
        for row in rows:
            remaining=maximum_bytes-tar_export_size(sizes)
            if remaining<0:raise ValueError("Archive exceeds budget")
            # Use the bounded read contract on the storage disk, not untrusted metadata.
            raw=disk.get_bounded(row.source,max_bytes=min(maximum_bytes,remaining+10240))
            if not isinstance(raw,bytes):raise IOError("Expected object bytes")
            sizes.append(len(raw))
            if tar_export_size(sizes)>maximum_bytes:raise ValueError("Archive exceeds budget")
            archive.addfile(tar_member_header(row.name,len(raw)),io.BytesIO(raw))
    result=output.getvalue()
    if len(result)>maximum_bytes:raise ValueError("Archive exceeds budget")
    return result

def tar_export_digest(raw):
    if not isinstance(raw,bytes):raise TypeError("Expected archive bytes")
    return hashlib.sha256(raw).hexdigest()

def tar_export_report(disk,objects,**policy):
    raw=tar_export_bytes(disk,objects,**policy)
    return {"bytes":len(raw),"sha256":tar_export_digest(raw),"data":raw}

def tar_export_publish(disk,objects,destination,target,**policy):
    raw=tar_export_bytes(disk,objects,**policy)
    return target.put_stream(object_key(destination),(raw,),max_bytes=len(raw),overwrite=False)

def tar_export_response(disk,objects,filename,**policy):
    from starlette.responses import Response
    from urllib.parse import quote
    if not isinstance(filename,str) or not filename.endswith(".tar") or "/" in filename or "\\" in filename:raise ValueError("Invalid filename")
    object_key(filename)
    raw=tar_export_bytes(disk,objects,**policy)
    return Response(raw,media_type="application/x-tar",headers={"Cache-Control":"private, no-store","Content-Disposition":"attachment; filename*=UTF-8''"+quote(filename,safe="")})
