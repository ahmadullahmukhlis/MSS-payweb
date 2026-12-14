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
