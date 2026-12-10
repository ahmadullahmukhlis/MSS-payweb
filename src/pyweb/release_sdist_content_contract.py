import tarfile
from pathlib import PurePosixPath
def verify_sdist(path,*,required=("pyproject.toml","PKG-INFO"),max_members=20000,max_bytes=536870912):
    files=set()
    roots=set()
    seen=set()
    total=0
    with tarfile.open(path,"r:gz") as archive:
        for i,member in enumerate(archive):
            if i>=max_members:raise ValueError("Archive member budget exceeded")
            p=PurePosixPath(member.name)
            if p.is_absolute() or not p.parts or ".." in p.parts or "\\" in member.name:raise ValueError("Unsafe archive path")
            if not (member.isfile() or member.isdir()):raise ValueError("Unsupported archive member")
            if p in seen:raise ValueError("Duplicate archive member")
            seen.add(p)
            roots.add(p.parts[0])
            total+=member.size
            if total>max_bytes:raise ValueError("Archive size budget exceeded")
            if member.isfile():files.add("/".join(p.parts[1:]))
    if len(roots)!=1 or not set(required)<=files:raise ValueError("Incomplete source distribution")
    return {"files":len(files),"bytes":total}
