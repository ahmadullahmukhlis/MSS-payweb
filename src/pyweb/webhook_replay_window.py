import hashlib
import hmac
import time
import re

def verify(body,timestamp,signature,secret,*,now=None,tolerance=300):
    if not isinstance(body,bytes) or len(body)>1048576 or not isinstance(secret,bytes) or len(secret)<32:raise ValueError("Invalid webhook configuration")
    if type(timestamp) is not int or not 0<=timestamp<2**63 or type(tolerance) is not int or not 1<=tolerance<=3600:raise ValueError("Invalid timestamp")
    current=time.time() if now is None else now
    if type(current) not in (int,float) or not 0<=current<2**63:raise ValueError("Invalid verification time")
    if abs(current-timestamp)>tolerance:return False
    if not isinstance(signature,str) or not re.fullmatch(r"[0-9a-f]{64}",signature):return False
    expected=hmac.new(secret,str(timestamp).encode()+b"."+body,hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected,signature)

def claim(leases,event_id,*,ttl=600,namespace=None):
    if not isinstance(event_id,str) or not event_id or len(event_id)>512 or type(ttl) is not int or not 1<=ttl<=86400:raise ValueError("Invalid replay claim")
    raw=event_id.encode()
    if namespace is not None:
        if not isinstance(namespace,str) or not 1<=len(namespace)<=128 or any(ord(c)<32 or ord(c)==127 for c in namespace):raise ValueError("Invalid replay namespace")
        scope=namespace.encode()
        raw=b"\x00"+len(scope).to_bytes(4,"big")+scope+raw
    return leases.acquire("webhook:"+hashlib.sha256(raw).hexdigest(),ttl) is not None
