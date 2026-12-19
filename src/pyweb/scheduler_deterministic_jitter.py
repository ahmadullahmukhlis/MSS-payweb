import hashlib

def jittered_slot(name,slot,window,*,namespace=None):
    if not isinstance(name,str) or not 1<=len(name)<=200 or any(ord(c)<32 or ord(c)==127 for c in name) or type(slot) is not int or not 0<=slot<2**63 or type(window) is not int or not 1<=window<=86400:raise ValueError("Invalid slot")
    if namespace is not None and (not isinstance(namespace,str) or not 1<=len(namespace)<=200 or any(ord(c)<32 or ord(c)==127 for c in namespace)):raise ValueError("Invalid namespace")
    raw=f"{name}:{slot}".encode()
    if namespace is not None:
        scope=namespace.encode()
        raw=b"\x00"+len(scope).to_bytes(4,"big")+scope+raw
    digest=hashlib.sha256(raw).digest()
    result=slot+int.from_bytes(digest[:8],"big")%window
    if result>=2**63:raise OverflowError("Jittered slot exceeds timestamp budget")
    return result
