import base64,hashlib
from pathlib import Path
def integrity_manifest(root,paths,*,max_bytes=16777216):
    root=Path(root).resolve()
    result={}
    for name in paths:
        if not isinstance(name,str) or not name or Path(name).is_absolute():raise ValueError("Invalid asset")
        path=(root/name).resolve()
        if not path.is_relative_to(root):raise ValueError("Asset outside root")
        with path.open("rb") as stream:
            digest=hashlib.sha384()
            total=0
            for chunk in iter(lambda:stream.read(65536),b""):
                total+=len(chunk)
                if total>max_bytes:raise ValueError("Asset exceeds budget")
                digest.update(chunk)
        result[name]="sha384-"+base64.b64encode(digest.digest()).decode("ascii")
    return result
