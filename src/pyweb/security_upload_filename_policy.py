import re
from pathlib import PurePosixPath

def attachment_name(name,*,extensions,max_length=128):
    if not isinstance(name,str) or not 1<=len(name)<=max_length:raise ValueError("Invalid filename")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*",name) or ".." in name or name.endswith("."):raise ValueError("Invalid filename")
    suffix=PurePosixPath(name).suffix.lower()
    if suffix not in frozenset(extensions):raise ValueError("Unsupported extension")
    return name
