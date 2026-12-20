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
