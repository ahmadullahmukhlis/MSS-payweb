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
    targets={t for _,t in result}
    if len(targets)!=len(result):raise ValueError("Duplicate archive path")
    for target in targets:
        parts=target.split("/")
        if any("/".join(parts[:i]) in targets for i in range(1,len(parts))):
            raise ValueError("Archive file/directory collision")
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

class _BoundedOutput:
    """Seekable ZIP output with a hard upper bound on its extent."""
    def __init__(self,stream,maximum):
        self.stream,self.maximum=stream,maximum
        self.origin=stream.tell()
        if self.origin!=0:raise ValueError("Expected archive stream at origin")
    def tell(self):return self.stream.tell()
    def seek(self,offset,whence=0):
        return self.stream.seek(offset,whence)
    def write(self,data):
        if self.tell()+len(data)>self.maximum:raise ValueError("Archive output exceeds budget")
        return self.stream.write(data)
    def flush(self):return self.stream.flush()


def write_archive(stream,storage,entries,*,maximum=16777216,max_output=None):
    if type(maximum) is not int or not 1<=maximum<=67108864:raise ValueError("Invalid archive budget")
    if max_output is None:max_output=maximum+1048576
    if type(max_output) is not int or not 1<=max_output<=83886080:
        raise ValueError("Invalid archive output budget")
    plan=archive_entries(entries)
    used=0;manifest=[]
    output=_BoundedOutput(stream,max_output)
    with ZipFile(output,"w") as archive:
        for source,target in plan:
            digest=hashlib.sha256();length=0
            with storage.open_read(source) as handle,archive.open(zip_info(target),"w") as member:
                while True:
                    size=min(65536,maximum-used+1)
                    chunk=handle.read(size)
                    if not isinstance(chunk,bytes) or len(chunk)>size:
                        raise ValueError("Invalid archive source read")
                    if not chunk:break
                    used+=len(chunk);length+=len(chunk)
                    if used>maximum:raise ValueError("Archive data exceeds budget")
                    member.write(chunk)
                    digest.update(chunk)
            manifest.append({"name":target,"bytes":length,"sha256":digest.hexdigest()})
    stream.truncate(stream.tell())
    return tuple(manifest)


@contextmanager
def archive_file(storage,entries,*,maximum=16777216,max_output=None):
    with SpooledTemporaryFile(max_size=1048576,mode="w+b") as stream:
        manifest=write_archive(stream,storage,entries,maximum=maximum,max_output=max_output)
        stream.seek(0)
        yield stream,manifest

def archive_bytes(storage,entries,*,maximum=16777216,max_output=None):
    with archive_file(storage,entries,maximum=maximum,max_output=max_output) as (stream,manifest):
        return stream.read(),manifest

def archive_publish(source,target,entries,destination,*,maximum=16777216,max_output=None):
    with archive_file(source,entries,maximum=maximum,max_output=max_output) as (stream,manifest):
        target.put_stream(destination,iter(lambda:stream.read(65536),b""),overwrite=False,
                          max_bytes=maximum+1048576 if max_output is None else max_output)
        return manifest

def authorized_archive(source,target,entries,destination,*,actor,authorize,maximum=16777216,max_output=None):
    rows=archive_entries(entries)
    destination=archive_path(destination)
    archive_authorize(rows,actor,authorize)
    if sync_call(authorize,actor,destination) is not True:raise PermissionError("Destination denied")
    return archive_publish(source,target,rows,destination,maximum=maximum,max_output=max_output)
