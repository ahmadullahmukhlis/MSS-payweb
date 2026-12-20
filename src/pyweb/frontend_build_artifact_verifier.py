from pathlib import Path,PurePosixPath
from itertools import islice

def verify_artifacts(root,required,*,max_file_bytes=52428800,max_total_bytes=536870912,maximum=10000):
    if any(type(v) is not int or v<1 for v in (max_file_bytes,max_total_bytes,maximum)) or maximum>100000 or isinstance(required,(str,bytes)):
        raise ValueError("Invalid artifact policy")
    names=list(islice(required,maximum+1))
    if not 1<=len(names)<=maximum:raise ValueError("Invalid artifact inventory")
    for name in names:
        if not isinstance(name,str) or not name or not name.isprintable() or "\\" in name:
            raise ValueError("Invalid artifact path")
        p=PurePosixPath(name)
        if p.is_absolute() or not p.parts or ".." in p.parts or p.as_posix()!=name:
            raise ValueError("Invalid artifact path")
    if len(set(names))!=len(names):raise ValueError("Duplicate artifact")
    root=Path(root).resolve()
    result={};total=0
    for name in names:
        path=(root/name).resolve()
        if not path.is_relative_to(root):raise ValueError("Artifact outside build root")
        if not path.is_file():raise FileNotFoundError(name)
        size=path.stat().st_size
        if not 0<size<=max_file_bytes:raise ValueError("Invalid artifact size")
        total+=size
        if total>max_total_bytes:raise ValueError("Aggregate artifact budget exceeded")
        result[name]=size
    return result
