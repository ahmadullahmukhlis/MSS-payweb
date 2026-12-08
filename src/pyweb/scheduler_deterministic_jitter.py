import hashlib

def jittered_slot(name,slot,window):
    if not isinstance(name,str) or not name or type(slot) is not int or slot<0 or type(window) is not int or not 1<=window<=86400:raise ValueError("Invalid slot")
    digest=hashlib.sha256(f"{name}:{slot}".encode()).digest()
    return slot+int.from_bytes(digest[:8],"big")%window
