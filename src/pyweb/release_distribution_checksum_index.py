import hashlib
from pathlib import Path

def distribution_checksums(root,*,max_bytes=536870912,max_files=100,max_total_bytes=None):
    if type(max_bytes) is not int or max_bytes<1 or type(max_files) is not int or not 1<=max_files<=10000 or (max_total_bytes is not None and (type(max_total_bytes) is not int or max_total_bytes<1)):raise ValueError("Invalid budget")
    result={};aggregate=0
    paths=[]
    for path in Path(root).iterdir():
        if path.name.endswith((".whl",".tar.gz")):
            paths.append(path)
            if len(paths)>max_files:raise ValueError("Distribution inventory exceeded")
    for path in sorted(paths):
        if path.is_symlink() or not path.is_file():raise ValueError("Invalid distribution")
        digest=hashlib.sha256()
        total=0
        with path.open("rb") as stream:
            for chunk in iter(lambda:stream.read(65536),b""):
                total+=len(chunk);aggregate+=len(chunk)
                if total>max_bytes or (max_total_bytes is not None and aggregate>max_total_bytes):raise ValueError("Distribution too large")
                digest.update(chunk)
        if not total:raise ValueError("Empty distribution")
        result[path.name]=digest.hexdigest()
    if not result:raise ValueError("No distributions")
    return result
