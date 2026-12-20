import hashlib
import re
import hmac
def content_address(data):
    if type(data) is not bytes:
        raise ValueError("Expected bytes")
    return "sha256:"+hashlib.sha256(data).hexdigest()
def address_digest(address):
    if not isinstance(address,str) or not re.fullmatch(r"sha256:[0-9a-f]{64}",address):
        raise ValueError("Invalid address")
    return address[7:]
def address_matches(address,data):
    return hmac.compare_digest(address_digest(address),address_digest(content_address(data)))
def address_path(address):
    digest=address_digest(address)
    return digest[:2]+"/"+digest[2:4]+"/"+digest
def address_inventory(items):
    if not isinstance(items,(list,tuple)) or len(items)>10000:
        raise ValueError("Invalid inventory")
    return tuple(dict.fromkeys(content_address(data) for data in items))
