"""Read one bounded file snapshot and validate its expected SHA-256."""
import hashlib,hmac,re

def read_verified(disk,name,*,sha256,max_bytes=1048576):
    if not isinstance(sha256,str) or not re.fullmatch(r"[0-9a-fA-F]{64}",sha256):
        raise ValueError("Expected SHA-256 digest")
    if type(max_bytes) is not int or not 0<=max_bytes<=16777216:raise ValueError("Invalid byte budget")
    reader=getattr(disk,"get_bounded",None)
    if not callable(reader):raise TypeError("Bounded storage reader required")
    data=reader(name,max_bytes=max_bytes)
    if not isinstance(data,bytes) or len(data)>max_bytes:raise ValueError("Invalid storage snapshot")
    if not hmac.compare_digest(hashlib.sha256(data).hexdigest(),sha256.lower()):
        raise ValueError("Storage checksum mismatch")
    return data
