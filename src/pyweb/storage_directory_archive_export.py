from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from tempfile import SpooledTemporaryFile
import hashlib
import re
from contextlib import contextmanager
from .orm_tools import sync_call

def archive_path(value):
    if not isinstance(value,str) or not value or len(value)>512 or value.startswith("/") or any(c in value for c in "\\:\x00") or any(p in ("",".","..") for p in value.split("/")) or any(ord(c)<32 for c in value):raise ValueError("Invalid archive path")
    return value

def archive_entries(entries,*,maximum=1000):
    if not isinstance(entries,(list,tuple)) or type(maximum) is not int or not 1<=maximum<=10000 or len(entries)>maximum:raise ValueError("Invalid entries")
    result=[]
    for source,target in entries:result.append((archive_path(source),archive_path(target)))
    if len({t for _,t in result})!=len(result):raise ValueError("Duplicate archive path")
    return tuple(sorted(result,key=lambda v:v[1]))

def archive_authorize(entries,actor,authorize):
    if actor is None or any(sync_call(authorize,actor,source) is not True for source,_ in entries):raise PermissionError("Archive denied")
    return entries

def zip_info(name):
    info=ZipInfo(archive_path(name),date_time=(1980,1,1,0,0,0))
    info.compress_type=ZIP_DEFLATED
    info.external_attr=0o600<<16
    return info

def bounded_object(storage,key,remaining):
    with storage.open_read(key) as handle:
        raw=handle.read(remaining+1)
    if not isinstance(raw,bytes) or len(raw)>remaining:raise ValueError("Archive data exceeds budget")
    return raw

def write_archive(stream,storage,entries,*,maximum=16777216):
    if type(maximum) is not int or not 1<=maximum<=67108864:raise ValueError("Invalid archive budget")
    used=0;manifest=[]
    with ZipFile(stream,"w") as archive:
        for source,target in archive_entries(entries):
            raw=bounded_object(storage,source,maximum-used)
            used+=len(raw)
            archive.writestr(zip_info(target),raw)
            manifest.append({"name":target,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()})
    return tuple(manifest)

@contextmanager
def archive_file(storage,entries,*,maximum=16777216):
    with SpooledTemporaryFile(max_size=1048576,mode="w+b") as stream:
        manifest=write_archive(stream,storage,entries,maximum=maximum)
        stream.seek(0)
        yield stream,manifest

def archive_bytes(storage,entries,*,maximum=16777216):
    with archive_file(storage,entries,maximum=maximum) as (stream,manifest):
        return stream.read(),manifest

def archive_publish(source,target,entries,destination,*,maximum=16777216):
    with archive_file(source,entries,maximum=maximum) as (stream,manifest):
        target.put_stream(destination,iter(lambda:stream.read(65536),b""),overwrite=False,max_bytes=maximum+1048576)
        return manifest

def authorized_archive(source,target,entries,destination,*,actor,authorize,maximum=16777216):
    rows=archive_authorize(archive_entries(entries),actor,authorize)
    if sync_call(authorize,actor,destination) is not True:raise PermissionError("Destination denied")
    return archive_publish(source,target,rows,archive_path(destination),maximum=maximum)
