import hashlib

def content_manifest(entries):
    """Create an ordered SHA-256 inventory for caller-provided byte payloads."""
    if not isinstance(entries,dict) or len(entries)>1000:
        raise ValueError("Invalid inventory")
    if any(not isinstance(k,str) or not k or len(k)>1024 or type(v) is not bytes for k,v in entries.items()):
        raise ValueError("Invalid entry")
    if sum(map(len,entries.values()))>64*1024*1024:
        raise ValueError("Inventory exceeds byte budget")
    return tuple((name,len(entries[name]),hashlib.sha256(entries[name]).hexdigest()) for name in sorted(entries))
