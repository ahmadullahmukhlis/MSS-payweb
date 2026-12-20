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
