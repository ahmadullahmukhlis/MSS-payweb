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


def digest_file_multiple(path,algorithms=("sha256","sha512"),*,maximum=10485760):
    if not isinstance(algorithms,(list,tuple)) or not 1<=len(algorithms)<=3 or len(set(algorithms))!=len(algorithms) or any(a not in ("sha256","sha384","sha512") for a in algorithms):
        raise ValueError("Invalid algorithms")
    if type(maximum) is not int or maximum<0:
        raise ValueError("Invalid byte budget")
    digests={name:hashlib.new(name) for name in algorithms}
    size=0
    with open(path,"rb") as stream:
        while block:=stream.read(min(65536,maximum-size+1)):
            size+=len(block)
            if size>maximum:
                raise ValueError("File exceeds budget")
            for digest in digests.values(): digest.update(block)
    return {name:h.hexdigest() for name,h in digests.items()}

def verify_file_multiple(path,expected,*,maximum=10485760):
    if not isinstance(expected,dict):
        raise ValueError("Expected digest mapping")
    actual=digest_file_multiple(path,tuple(expected),maximum=maximum)
    return all(_matches(actual[k],v) for k,v in expected.items())

def relative_manifest(root,paths,*,maximum_files=1000,maximum_bytes=10485760):
    from .filesystem_paths import path_inventory,resolve_under
    if type(maximum_bytes) is not int or maximum_bytes<0:
        raise ValueError("Invalid manifest budget")
    result={};remaining=maximum_bytes
    for name in path_inventory(paths,maximum=maximum_files):
        digest,size=digest_file_limited(resolve_under(root,name),remaining)
        result[name]={"size":size,"sha256":digest}
        remaining-=size
    return result

def verify_relative_manifest(root,manifest,*,maximum_bytes=10485760):
    if not isinstance(manifest,dict):
        raise TypeError("Expected manifest")
    try:
        rows=validate_relative_manifest(manifest)
        return relative_manifest(root,tuple(rows),maximum_bytes=maximum_bytes)==rows
    except (OSError,ValueError,TypeError):
        return False

def manifest_difference(before,after):
    if not isinstance(before,dict) or not isinstance(after,dict):
        raise TypeError("Expected manifests")
    return {"added":tuple(sorted(after.keys()-before.keys())),"removed":tuple(sorted(before.keys()-after.keys())),"changed":tuple(sorted(k for k in before.keys()&after.keys() if before[k]!=after[k]))}

def manifest_digest(manifest):
    import json
    if not isinstance(manifest,dict):
        raise TypeError("Expected manifest")
    return digest_bytes(json.dumps(manifest,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8"))

def file_matches_entry(path,entry,*,maximum=10485760):
    actual,size=digest_file_limited(path,maximum)
    return type(entry.get("size")) is int and entry["size"]==size and _matches(actual,entry.get("sha256"))

def atomic_stream_verified(path,stream,expected,*,maximum=10485760,algorithm="sha256"):
    if type(maximum) is not int or maximum<0 or algorithm not in ("sha256","sha384","sha512"):
        raise ValueError("Invalid stream policy")
    path=Path(path);fd,name=tempfile.mkstemp(dir=path.parent)
    digest=hashlib.new(algorithm);total=0
    try:
        with os.fdopen(fd,"wb") as target:
            while True:
                data=stream.read(min(65536,maximum-total+1))
                if not isinstance(data,bytes):
                    raise TypeError("Expected binary stream")
                if not data: break
                total+=len(data)
                if total>maximum: raise ValueError("Stream exceeds budget")
                digest.update(data);target.write(data)
            if not _matches(digest.hexdigest(),expected):
                raise ValueError("Integrity check failed")
            target.flush();os.fsync(target.fileno())
        os.replace(name,path)
        return total
    finally:
        if os.path.exists(name): os.unlink(name)

def atomic_copy_verified(source,target,expected,*,maximum=10485760,algorithm="sha256"):
    with open(source,"rb") as stream:
        return atomic_stream_verified(target,stream,expected,maximum=maximum,algorithm=algorithm)

def digest_ranges(path,ranges,*,maximum=1000,algorithm="sha256"):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000:
        raise ValueError("Invalid range budget")
    selected=tuple(islice(ranges,maximum+1))
    if len(selected)>maximum:
        raise ValueError("Too many ranges")
    return tuple(digest_range(path,offset,length,algorithm=algorithm) for offset,length in selected)

def validate_relative_manifest(manifest):
    import re
    from .filesystem_paths import path_inventory
    if not isinstance(manifest,dict) or len(manifest)>1000: raise ValueError('Invalid manifest')
    paths=tuple(manifest)
    if paths!=path_inventory(paths): raise ValueError('Noncanonical path')
    for row in manifest.values():
        if not isinstance(row,dict) or set(row)!={'size','sha256'} or type(row['size']) is not int or row['size']<0 or not isinstance(row['sha256'],str) or not re.fullmatch(r'[a-f0-9]{64}',row['sha256']): raise ValueError('Invalid manifest entry')
    return {k:dict(v) for k,v in manifest.items()}

def relative_manifest_size(manifest):
    return sum(row['size'] for row in validate_relative_manifest(manifest).values())

def manifest_select(manifest,names):
    rows=validate_relative_manifest(manifest)
    from .filesystem_paths import path_inventory
    return {name:rows[name] for name in path_inventory(names)}

def manifest_require_budget(manifest,maximum):
    if type(maximum) is not int or maximum<0 or relative_manifest_size(manifest)>maximum: raise ValueError('Manifest exceeds budget')
    return validate_relative_manifest(manifest)

def manifest_merge(*manifests):
    result={}
    for manifest in manifests:
        rows=validate_relative_manifest(manifest)
        if any(k in result and result[k]!=v for k,v in rows.items()): raise ValueError('Conflicting manifest entry')
        result.update(rows)
    return validate_relative_manifest(result)

def manifest_verify_digest(manifest,expected):
    return _matches(manifest_digest(validate_relative_manifest(manifest)),expected)

def require_relative_manifest(root,manifest,*,maximum_bytes=10485760):
    rows=manifest_require_budget(manifest,maximum_bytes)
    if not verify_relative_manifest(root,rows,maximum_bytes=maximum_bytes): raise ValueError('Manifest verification failed')
    return rows

def manifest_changed_files(root,manifest,*,maximum_bytes=10485760):
    from .filesystem_paths import resolve_under
    rows=manifest_require_budget(manifest,maximum_bytes); remaining=maximum_bytes; changed=[]
    for path,entry in rows.items():
        try:
            digest,size=digest_file_limited(resolve_under(root,path),remaining)
            remaining-=size
            if size!=entry['size'] or not _matches(digest,entry['sha256']): changed.append(path)
        except (OSError,ValueError): changed.append(path)
    return tuple(changed)

def verify_ranges(path,ranges,expected,*,algorithm='sha256'):
    if not isinstance(expected,(list,tuple)) or len(expected)>1000: raise ValueError('Invalid digest list')
    actual=digest_ranges(path,ranges,algorithm=algorithm)
    return len(actual)==len(expected) and all(_matches(a,b) for a,b in zip(actual,expected))

def read_manifest_file(root,manifest,name,*,maximum=1048576):
    from .filesystem_paths import resolve_under
    entry=validate_relative_manifest(manifest)[name]
    if type(maximum) is not int or maximum<0 or entry['size']>maximum: raise ValueError('File exceeds budget')
    data=read_verified(resolve_under(root,name),entry['sha256'],maximum=maximum)
    if len(data)!=entry['size']: raise ValueError('File size mismatch')
    return data
