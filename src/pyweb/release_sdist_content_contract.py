import tarfile
from pathlib import PurePosixPath
from itertools import islice

def verify_sdist(path,*,required=("pyproject.toml","PKG-INFO"),max_members=20000,max_bytes=536870912,forbidden=()):
    if any(type(v) is not int or v<1 for v in (max_members,max_bytes)):
        raise ValueError("Invalid archive budget")
    def inventory(values):
        if isinstance(values,(str,bytes)):raise ValueError("Invalid archive manifest")
        rows=list(islice(values,max_members+1))
        if len(rows)>max_members:raise ValueError("Manifest budget exceeded")
        for value in rows:
            if not isinstance(value,str) or not value.isprintable() or not value:raise ValueError("Invalid manifest path")
            p=PurePosixPath(value)
            if not p.parts or p.is_absolute() or ".." in p.parts or "\\" in value or p.as_posix()!=value:
                raise ValueError("Invalid manifest path")
        return set(rows)
    required=inventory(required)
    forbidden=inventory(forbidden)
    if required&forbidden:raise ValueError("Conflicting archive policy")
    files=set()
    roots=set()
    seen=set()
    total=0
    with tarfile.open(path,"r:gz") as archive:
        for i,member in enumerate(archive):
            if i>=max_members:raise ValueError("Archive member budget exceeded")
            p=PurePosixPath(member.name)
            if p.is_absolute() or not p.parts or ".." in p.parts or "\\" in member.name or not member.name.isprintable() or p.as_posix()!=member.name.rstrip("/"):raise ValueError("Unsafe archive path")
            if not (member.isfile() or member.isdir()):raise ValueError("Unsupported archive member")
            if p in seen:raise ValueError("Duplicate archive member")
            seen.add(p)
            roots.add(p.parts[0])
            if member.size<0:raise ValueError("Invalid member size")
            total+=member.size
            if total>max_bytes:raise ValueError("Archive size budget exceeded")
            if member.isfile():
                if len(p.parts)<2:raise ValueError("File outside distribution directory")
                files.add("/".join(p.parts[1:]))
    if len(roots)!=1 or not required<=files:raise ValueError("Incomplete source distribution")
    if files&forbidden:raise ValueError("Forbidden distribution file")
    return {"files":len(files),"bytes":total}
