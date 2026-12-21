from importlib.resources import files
from pathlib import PurePosixPath
def verify_resources(package,required,*,root_lookup=files):
    root=root_lookup(package)
    result=[]
    for name in required:
        p=PurePosixPath(name)
        if p.is_absolute() or not p.parts or ".." in p.parts or "\\" in name:raise ValueError("Invalid resource name")
        target=root.joinpath(*p.parts)
        if not target.is_file():raise FileNotFoundError(name)
        result.append(name)
    if not result:raise ValueError("Required resources missing")
    return sorted(set(result))

def verify_resource_checksums(package,manifest,*,root_lookup=files,maximum=1000,max_bytes=16777216):
    """Verify trusted resource hashes with a shared read budget; no extraction."""
    import hashlib
    import hmac
    import re
    if type(maximum) is not int or not 1<=maximum<=10000 or type(max_bytes) is not int or not 1<=max_bytes<=1073741824:
        raise ValueError("Invalid resource budget")
    if not isinstance(manifest,dict) or not 1<=len(manifest)<=maximum:
        raise ValueError("Invalid resource manifest")
    for name,checksum in manifest.items():
        if not isinstance(name,str) or not name or not name.isprintable() or len(name)>1024:
            raise ValueError("Invalid resource name")
        p=PurePosixPath(name)
        if p.is_absolute() or not p.parts or ".." in p.parts or "\\" in name or p.as_posix()!=name:
            raise ValueError("Invalid resource name")
        if not isinstance(checksum,str) or not re.fullmatch(r"[0-9a-f]{64}",checksum):
            raise ValueError("Invalid resource checksum")
    root=root_lookup(package)
    remaining=max_bytes
    result={}
    for name,expected in sorted(manifest.items()):
        target=root.joinpath(*PurePosixPath(name).parts)
        if not target.is_file(): raise FileNotFoundError(name)
        digest=hashlib.sha256()
        with target.open("rb") as stream:
            while True:
                chunk=stream.read(min(65536,remaining+1))
                if not chunk: break
                remaining-=len(chunk)
                if remaining<0: raise ValueError("Resource byte budget exceeded")
                digest.update(chunk)
        actual=digest.hexdigest()
        if not hmac.compare_digest(actual,expected): raise ValueError("Resource checksum mismatch")
        result[name]=actual
    return result

def resource_names(names,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000 or isinstance(names,(str,bytes)): raise ValueError('Invalid resource budget')
    rows=tuple(islice(names,maximum+1))
    if len(rows)>maximum or any(not isinstance(n,str) or not n or not n.isprintable() or len(n)>1024 or '\\' in n or PurePosixPath(n).is_absolute() or not PurePosixPath(n).parts or '..' in PurePosixPath(n).parts or PurePosixPath(n).as_posix()!=n for n in rows) or len(set(rows))!=len(rows): raise ValueError('Invalid resource selection')
    return rows

def resource_presence(package,names,*,root_lookup=files):
    root=root_lookup(package)
    return {n:root.joinpath(*PurePosixPath(n).parts).is_file() for n in resource_names(names)}

def missing_resources(package,names,**options):
    return tuple(n for n,v in resource_presence(package,names,**options).items() if not v)

def read_resource(package,name,*,root_lookup=files,max_bytes=1048576):
    resource_names([name])
    if type(max_bytes) is not int or not 0<=max_bytes<=16777216: raise ValueError('Invalid byte budget')
    with root_lookup(package).joinpath(*PurePosixPath(name).parts).open('rb') as stream: raw=stream.read(max_bytes+1)
    if len(raw)>max_bytes: raise ValueError('Resource byte budget exceeded')
    return raw

def resource_size(package,name,**options):
    return len(read_resource(package,name,**options))

def resource_digest(package,name,**options):
    import hashlib
    return hashlib.sha256(read_resource(package,name,**options)).hexdigest()

def resource_manifest(package,names,*,root_lookup=files,max_bytes=16777216):
    import hashlib
    if type(max_bytes) is not int or not 0<=max_bytes<=16777216: raise ValueError('Invalid byte budget')
    result={};remaining=max_bytes
    for n in resource_names(names):
        raw=read_resource(package,n,root_lookup=root_lookup,max_bytes=remaining);remaining-=len(raw);result[n]=hashlib.sha256(raw).hexdigest()
    return result

def resource_manifest_changes(before,after):
    if not isinstance(before,dict) or not isinstance(after,dict): raise ValueError('Invalid manifests')
    return {'added':tuple(sorted(after.keys()-before.keys())),'removed':tuple(sorted(before.keys()-after.keys())),'changed':tuple(sorted(k for k in before.keys()&after.keys() if before[k]!=after[k]))}

def resource_manifest_report(package,manifest,*,root_lookup=files,max_bytes=16777216):
    actual=resource_manifest(package,list(manifest),root_lookup=root_lookup,max_bytes=max_bytes)
    return {'count':len(actual),'mismatches':resource_manifest_changes(manifest,actual)['changed']}

def require_resource_budget(package,names,*,root_lookup=files,max_bytes=16777216):
    return tuple(resource_manifest(package,names,root_lookup=root_lookup,max_bytes=max_bytes))
