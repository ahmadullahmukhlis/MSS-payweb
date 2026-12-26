import hashlib
import hmac
import time
import re

def verify(body,timestamp,signature,secret,*,now=None,tolerance=300,max_bytes=1048576):
    _body_budget(body,max_bytes)
    if not isinstance(secret,bytes) or len(secret)<32:raise ValueError("Invalid webhook configuration")
    if type(timestamp) is not int or not 0<=timestamp<2**63 or type(tolerance) is not int or not 1<=tolerance<=3600:raise ValueError("Invalid timestamp")
    current=time.time() if now is None else now
    if type(current) not in (int,float) or not 0<=current<2**63:raise ValueError("Invalid verification time")
    if abs(current-timestamp)>tolerance:return False
    if not isinstance(signature,str) or not re.fullmatch(r"[0-9a-f]{64}",signature):return False
    return hmac.compare_digest(signing_digest(body,timestamp,secret,max_bytes=max_bytes),signature)

def claim(leases,event_id,*,ttl=600,namespace=None):
    if not isinstance(event_id,str) or not event_id or len(event_id)>512 or type(ttl) is not int or not 1<=ttl<=86400:raise ValueError("Invalid replay claim")
    raw=event_id.encode()
    prefix="webhook:"
    if namespace is not None:
        if not isinstance(namespace,str) or not 1<=len(namespace)<=128 or any(ord(c)<32 or ord(c)==127 for c in namespace):raise ValueError("Invalid replay namespace")
        scope=namespace.encode()
        raw=len(scope).to_bytes(4,"big")+scope+raw
        prefix="webhook-ns:"
    return leases.acquire(prefix+hashlib.sha256(raw).hexdigest(),ttl) is not None

def _body_budget(body,max_bytes):
    if type(max_bytes) is not int or not 1<=max_bytes<=16777728 or not isinstance(body,bytes) or len(body)>max_bytes:
        raise ValueError("Invalid webhook body budget")

def signing_digest(body,timestamp,secret,*,max_bytes=1048576):
    _body_budget(body,max_bytes)
    if not isinstance(secret,bytes) or len(secret)<32 or type(timestamp) is not int or timestamp<0:
        raise ValueError("Invalid webhook signing input")
    digest=hmac.new(secret,str(timestamp).encode()+b".",hashlib.sha256)
    digest.update(body)
    return digest.hexdigest()

def signature_header(body,timestamp,secret):
    return "t="+str(timestamp)+",v1="+signing_digest(body,timestamp,secret)

def parse_signature_header(header):
    import re
    if not isinstance(header,str) or len(header)>2048:raise ValueError("Invalid signature header")
    result={}
    for item in header.split(","):
        key,sep,value=item.strip().partition("=")
        if not sep or key not in ("t","v1") or key in result:raise ValueError("Invalid signature header")
        result[key]=value
    if set(result)!={"t","v1"} or not re.fullmatch(r"0|[1-9][0-9]{0,15}",result["t"]) or not re.fullmatch(r"[a-f0-9]{64}",result["v1"]):
        raise ValueError("Invalid signature header")
    return int(result["t"]),result["v1"]

def timestamp_age(timestamp,now):
    import math
    if type(timestamp) is not int or timestamp<0 or type(now) not in (int,float) or not math.isfinite(now):
        raise ValueError("Invalid clock")
    return now-timestamp

def within_window(timestamp,now,tolerance=300):
    if type(tolerance) is not int or not 1<=tolerance<=3600:raise ValueError("Invalid tolerance")
    return abs(timestamp_age(timestamp,now))<=tolerance

def verify_header(body,header,secret,*,now=None,tolerance=300):
    try:
        timestamp,digest=parse_signature_header(header)
        current=time.time() if now is None else now
        return within_window(timestamp,current,tolerance) and hmac.compare_digest(signing_digest(body,timestamp,secret),digest)
    except (ValueError,TypeError,OverflowError):return False

def verify_rotating_header(body,header,secrets,*,now=None,tolerance=300):
    if not isinstance(secrets,(tuple,list)) or not 1<=len(secrets)<=5 or any(not isinstance(k,bytes) or len(k)<32 for k in secrets):
        raise ValueError("Invalid signing key ring")
    current=time.time() if now is None else now
    matches=[verify_header(body,header,key,now=current,tolerance=tolerance) for key in secrets]
    return any(matches)

def provider_event_key(provider,event_id):
    import json,re
    if not isinstance(provider,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,80}",provider) or not isinstance(event_id,str) or not 1<=len(event_id)<=512 or any(ord(c)<32 for c in event_id):
        raise ValueError("Invalid provider event")
    return hashlib.sha256(json.dumps([provider,event_id],ensure_ascii=True,separators=(",",":")).encode()).hexdigest()

def claim_provider_event(leases,provider,event_id,*,ttl=600):
    return claim(leases,provider_event_key(provider,event_id),ttl=ttl)

def verify_and_claim(leases,provider,event_id,body,header,secret,*,now=None,tolerance=300,ttl=7200):
    if type(tolerance) is not int or not 1<=tolerance<=3600 or type(ttl) is not int or not 2*tolerance<=ttl<=86400:
        raise ValueError("Replay lease must cover signature window")
    if not verify_header(body,header,secret,now=now,tolerance=tolerance):return False
    # event_id must be extracted from the authenticated body by the caller.
    return claim_provider_event(leases,provider,event_id,ttl=ttl)
