import hashlib,hmac,os,tempfile
from pathlib import Path
def digest_bytes(data,algorithm="sha256"):
    if algorithm not in ("sha256","sha384","sha512"):raise ValueError("Unsupported algorithm")
    return hashlib.new(algorithm,data).hexdigest()
def digest_stream(stream,algorithm="sha256",chunk_size=65536):
    if algorithm not in ("sha256","sha384","sha512") or type(chunk_size) is not int or not 1<=chunk_size<=1048576:raise ValueError("Invalid arguments")
    h=hashlib.new(algorithm)
    while block:=stream.read(chunk_size):h.update(block)
    return h.hexdigest()
def digest_file(path,algorithm="sha256"):
    with open(path,"rb") as stream:return digest_stream(stream,algorithm)
def _matches(actual,expected):
    return isinstance(expected,str) and expected.isascii() and hmac.compare_digest(actual,expected)
def verify_bytes(data,expected,algorithm="sha256"):return _matches(digest_bytes(data,algorithm),expected)
def verify_file(path,expected,algorithm="sha256"):return _matches(digest_file(path,algorithm),expected)
def file_size(path):return Path(path).stat().st_size
def file_manifest(paths):
    return [{"path":str(p),"size":file_size(p),"sha256":digest_file(p)} for p in paths]
def verify_manifest(entries):
    try:
        return all(type(e["size"]) is int and e["size"]>=0 and file_size(e["path"])==e["size"] and verify_file(e["path"],e["sha256"]) for e in entries)
    except (OSError,KeyError,TypeError,ValueError):
        return False
def atomic_write(path,data):
    path=Path(path);fd,name=tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as stream:stream.write(data);stream.flush();os.fsync(stream.fileno())
        os.replace(name,path)
    finally:
        if os.path.exists(name):os.unlink(name)
def atomic_text(path,text):atomic_write(path,text.encode("utf-8"))
def files_equal(left,right):return file_size(left)==file_size(right) and hmac.compare_digest(digest_file(left),digest_file(right))
def read_verified(path,expected,maximum=1048576):
    if type(maximum) is not int or maximum<0:raise ValueError("Invalid limit")
    with open(path,"rb") as f:data=f.read(maximum+1)
    if len(data)>maximum or not verify_bytes(data,expected):raise ValueError("Integrity or size check failed")
    return data

def digest_stream_limited(stream, maximum, *, algorithm="sha256", chunk_size=65536):
    if type(maximum) is not int or maximum < 0 or type(chunk_size) is not int or not 1 <= chunk_size <= 1048576:
        raise ValueError("Invalid stream limits")
    if algorithm not in ("sha256","sha384","sha512"):
        raise ValueError("Unsupported algorithm")
    h, total = hashlib.new(algorithm), 0
    while True:
        block = stream.read(min(chunk_size, maximum-total+1))
        if not isinstance(block, bytes):
            raise TypeError("Expected binary stream")
        if not block:
            return h.hexdigest(), total
        total += len(block)
        if total > maximum:
            raise ValueError("Stream exceeds byte budget")
        h.update(block)

def digest_file_limited(path, maximum, *, algorithm="sha256"):
    with open(path, "rb") as stream:
        return digest_stream_limited(stream, maximum, algorithm=algorithm)

def verify_stream_limited(stream, expected, maximum, *, algorithm="sha256"):
    actual, _ = digest_stream_limited(stream, maximum, algorithm=algorithm)
    return _matches(actual, expected)

def digest_multiple(data, algorithms=("sha256","sha512")):
    if not isinstance(algorithms,(list,tuple)) or not 1 <= len(algorithms) <= 3 or len(set(algorithms)) != len(algorithms):
        raise ValueError("Invalid algorithms")
    return {name:digest_bytes(data,name) for name in algorithms}

def verify_multiple(data, expected):
    if not isinstance(expected,dict) or not 1 <= len(expected) <= 3:
        raise ValueError("Invalid digest inventory")
    actual = digest_multiple(data,tuple(expected))
    return all(_matches(actual[k], v) for k,v in expected.items())

def manifest_entry(path, maximum):
    digest, size = digest_file_limited(path, maximum)
    return {"path":str(path),"size":size,"sha256":digest}

def manifest_total_size(entries):
    total = 0
    for entry in entries:
        size = entry["size"]
        if type(size) is not int or size < 0:
            raise ValueError("Invalid manifest size")
        total += size
    return total

def verify_entry(entry, maximum):
    size = entry["size"]
    if type(size) is not int or size < 0:
        raise ValueError("Invalid manifest size")
    actual, count = digest_file_limited(entry["path"], maximum)
    return size == count and _matches(actual, entry["sha256"])

def digest_range(path, offset, length, *, algorithm="sha256"):
    if type(offset) is not int or offset < 0 or type(length) is not int or length < 0:
        raise ValueError("Invalid byte range")
    if algorithm not in ("sha256","sha384","sha512"):
        raise ValueError("Unsupported algorithm")
    h = hashlib.new(algorithm)
    with open(path,"rb") as stream:
        if offset > os.fstat(stream.fileno()).st_size:
            raise ValueError("Range outside file")
        stream.seek(offset)
        remaining = length
        while remaining:
            block = stream.read(min(65536,remaining))
            if not block:
                raise ValueError("Incomplete byte range")
            h.update(block)
            remaining -= len(block)
    return h.hexdigest()

def atomic_write_verified(path, data, expected, *, algorithm="sha256"):
    if not isinstance(data, bytes) or not verify_bytes(data, expected, algorithm):
        raise ValueError("Integrity check failed")
    atomic_write(path, data)
