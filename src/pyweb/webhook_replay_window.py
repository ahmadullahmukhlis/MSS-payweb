import hashlib
import hmac
import time

def verify(body,timestamp,signature,secret,*,now=None,tolerance=300):
    if not isinstance(body,bytes) or len(body)>1048576 or not isinstance(secret,bytes) or len(secret)<32:
        raise ValueError("Invalid webhook configuration")
    if type(timestamp) is not int or type(tolerance) is not int or not 1<=tolerance<=3600:
        raise ValueError("Invalid timestamp")
    if abs((time.time() if now is None else now)-timestamp)>tolerance: return False
    expected=hmac.new(secret,str(timestamp).encode()+b"."+body,hashlib.sha256).hexdigest()
    return isinstance(signature,str) and signature.isascii() and hmac.compare_digest(expected,signature)

def claim(leases,event_id,*,ttl=600):
    if not isinstance(event_id,str) or not event_id or len(event_id)>512 or type(ttl) is not int or not 1<=ttl<=86400:
        raise ValueError("Invalid replay claim")
    return leases.acquire("webhook:"+hashlib.sha256(event_id.encode()).hexdigest(),ttl) is not None
