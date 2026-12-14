import hashlib
from pathlib import Path
def distribution_checksums(root,*,max_bytes=536870912):
    if type(max_bytes) is not int or max_bytes<1:raise ValueError("Invalid budget")
    result={}
    for path in sorted(Path(root).iterdir()):
        if not path.name.endswith((".whl",".tar.gz")):continue
        if path.is_symlink() or not path.is_file():raise ValueError("Invalid distribution")
        digest=hashlib.sha256()
        total=0
        with path.open("rb") as stream:
            for chunk in iter(lambda:stream.read(65536),b""):
                total+=len(chunk)
                if total>max_bytes:raise ValueError("Distribution too large")
                digest.update(chunk)
        if not total:raise ValueError("Empty distribution")
        result[path.name]=digest.hexdigest()
    if not result:raise ValueError("No distributions")
    return result
