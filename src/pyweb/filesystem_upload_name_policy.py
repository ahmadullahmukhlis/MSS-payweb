import unicodedata
from pathlib import PurePosixPath
def upload_name(value,*,extensions=None):
    if not isinstance(value,str): raise ValueError("Invalid name")
    value=unicodedata.normalize("NFC",value)
    if not value or len(value.encode("utf-8"))>255 or value.strip()!=value or value.startswith(".") or any(c in "/\\:" or unicodedata.category(c).startswith("C") for c in value):
        raise ValueError("Invalid name")
    if extensions is not None:
        if isinstance(extensions,(str,bytes)): raise TypeError("Expected extension collection")
        from itertools import islice
        import re
        allowed=tuple(islice(extensions,101))
        if not allowed or len(allowed)>100 or any(not isinstance(e,str) or not re.fullmatch(r"\.[A-Za-z0-9]{1,20}",e) for e in allowed):
            raise ValueError("Invalid extension policy")
        if PurePosixPath(value).suffix.lower() not in {e.lower() for e in allowed}: raise ValueError("Extension not allowed")
    return value
