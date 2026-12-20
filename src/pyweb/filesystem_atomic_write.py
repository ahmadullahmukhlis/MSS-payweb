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
