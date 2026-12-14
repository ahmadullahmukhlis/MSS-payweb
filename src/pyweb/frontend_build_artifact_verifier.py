from pathlib import Path
def verify_artifacts(root,required,*,max_file_bytes=52428800):
    if type(max_file_bytes) is not int or max_file_bytes<1:raise ValueError("Invalid budget")
    root=Path(root).resolve()
    result={}
    for name in required:
        if not isinstance(name,str) or not name or Path(name).is_absolute():raise ValueError("Invalid artifact path")
        path=(root/name).resolve()
        if not path.is_relative_to(root):raise ValueError("Artifact outside build root")
        if not path.is_file():raise FileNotFoundError(name)
        size=path.stat().st_size
        if not 0<size<=max_file_bytes:raise ValueError("Invalid artifact size")
        result[name]=size
    if not result:raise ValueError("Required artifacts missing")
    return result
