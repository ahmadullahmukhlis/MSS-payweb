import unicodedata
from pathlib import PurePosixPath
def upload_name(value,*,extensions=None):
    if not isinstance(value,str): raise ValueError("Invalid name")
    value=unicodedata.normalize("NFC",value)
    if not value or len(value.encode("utf-8"))>255 or value.strip()!=value or value.startswith(".") or any(c in "/\\:" or unicodedata.category(c).startswith("C") for c in value):
        raise ValueError("Invalid name")
    if extensions is not None:
        if isinstance(extensions,str): raise TypeError("Expected extension collection")
        if PurePosixPath(value).suffix.lower() not in {e.lower() for e in extensions}: raise ValueError("Extension not allowed")
    return value
