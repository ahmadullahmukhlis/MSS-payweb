import os,tempfile
from pathlib import Path

def atomic_write(path, data, *, maximum=10485760):
    if not isinstance(data,bytes): raise TypeError("Expected bytes")
    if type(maximum) is not int or maximum<0 or len(data)>maximum: raise ValueError("Invalid size")
    path=Path(path)
    fd,tmp=tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)
    return len(data)

def _atomic_stream(path,chunks,*,maximum,expected_digest=None,durable=False,exclusive=False):
    import hashlib,hmac
    if type(maximum) is not int or maximum<0 or type(durable) is not bool or type(exclusive) is not bool:
        raise ValueError("Invalid write policy")
    if expected_digest is not None:
        import re
        if not isinstance(expected_digest,str) or not re.fullmatch(r"[0-9a-f]{64}",expected_digest): raise ValueError("Invalid digest")
    path=Path(path)
    fd,tmp=tempfile.mkstemp(dir=path.parent)
    total=0
    digest=hashlib.sha256()
    try:
        with os.fdopen(fd,"wb") as stream:
            for index,chunk in enumerate(chunks):
                if index>=1000000 or not isinstance(chunk,bytes) or total+len(chunk)>maximum: raise ValueError("Invalid chunk or budget exceeded")
                stream.write(chunk);digest.update(chunk);total+=len(chunk)
            stream.flush();os.fsync(stream.fileno())
        if expected_digest is not None and not hmac.compare_digest(digest.hexdigest(),expected_digest): raise ValueError("Digest mismatch")
        if exclusive: os.link(tmp,path)
        else: os.replace(tmp,path)
        if durable:
            directory=os.open(path.parent,os.O_RDONLY|getattr(os,"O_DIRECTORY",0))
            try: os.fsync(directory)
            finally: os.close(directory)
        return {"size":total,"sha256":digest.hexdigest()}
    finally:
        try: os.unlink(tmp)
        except FileNotFoundError: pass

def atomic_write_chunks(path,chunks,*,maximum=10485760):
    return _atomic_stream(path,chunks,maximum=maximum)["size"]

def atomic_write_verified(path,data,expected_digest,*,maximum=10485760):
    return _atomic_stream(path,[data],maximum=maximum,expected_digest=expected_digest)["size"]

def atomic_write_digest(path,data,*,maximum=10485760):
    return _atomic_stream(path,[data],maximum=maximum)

def atomic_create(path,data,*,maximum=10485760):
    return _atomic_stream(path,[data],maximum=maximum,exclusive=True)["size"]

def atomic_write_durable(path,data,*,maximum=10485760):
    return _atomic_stream(path,[data],maximum=maximum,durable=True)["size"]

def atomic_write_text(path,text,*,maximum=10485760):
    if not isinstance(text,str): raise TypeError("Expected text")
    return atomic_write(path,text.encode("utf-8"),maximum=maximum)

def atomic_write_json(path,value,*,maximum=10485760):
    import json
    return atomic_write_text(path,json.dumps(value,ensure_ascii=False,sort_keys=True,allow_nan=False,separators=(",",":")),maximum=maximum)

def atomic_copy_file(source,destination,*,maximum=10485760,chunk_size=65536):
    if type(chunk_size) is not int or not 1<=chunk_size<=1048576: raise ValueError("Invalid chunk size")
    with open(source,"rb") as stream:
        return atomic_write_chunks(destination,iter(lambda:stream.read(chunk_size),b""),maximum=maximum)

def atomic_write_under(root,relative,data,*,maximum=10485760):
    from .filesystem_paths import resolve_under
    return atomic_write(resolve_under(root,relative),data,maximum=maximum)

def atomic_create_json(path,value,*,maximum=10485760):
    import json
    raw=json.dumps(value,ensure_ascii=False,sort_keys=True,allow_nan=False,separators=(",",":")).encode()
    return atomic_create(path,raw,maximum=maximum)
