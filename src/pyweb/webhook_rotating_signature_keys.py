"""Verify a webhook against a named, configured key; does not claim replay IDs."""
from dataclasses import dataclass
from .webhook_replay_window import verify
import re

@dataclass(frozen=True)
class WebhookKey:
    secret: bytes
    starts: int
    ends: int

class RotatingWebhookKeys:
    def __init__(self,keys,*,tolerance=300):
        if not isinstance(keys,dict) or not 1<=len(keys)<=16 or type(tolerance) is not int or not 1<=tolerance<=3600:
            raise ValueError("Invalid rotation policy")
        for name,key in keys.items():
            if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",name) or not isinstance(key,WebhookKey) or not isinstance(key.secret,bytes) or len(key.secret)<32 or type(key.starts) is not int or type(key.ends) is not int or not 0<=key.starts<key.ends:
                raise ValueError("Invalid verification key")
        self.keys=dict(keys)
        self.tolerance=tolerance
    def verify(self,key_id,body,timestamp,signature,*,now,max_bytes=1048576):
        if not isinstance(key_id,str) or key_id not in self.keys or type(timestamp) is not int or type(now) is not int:
            return False
        key=self.keys[key_id]
        if not key.starts<=timestamp<key.ends or not key.starts<=now<key.ends: return False
        return verify(body,timestamp,signature,key.secret,now=now,tolerance=self.tolerance,max_bytes=max_bytes)

def rotation_key_status(ring,key_id,now):
    if type(now) is not int or now<0 or key_id not in ring.keys: raise ValueError('Invalid key or time')
    key=ring.keys[key_id]
    return 'pending' if now<key.starts else 'expired' if now>=key.ends else 'active'

def rotation_active_ids(ring,now):
    return tuple(sorted(k for k in ring.keys if rotation_key_status(ring,k,now)=='active'))

def rotation_inventory(ring,now):
    return [{'id':name,'starts':key.starts,'ends':key.ends,'status':rotation_key_status(ring,name,now)} for name,key in sorted(ring.keys.items())]

def rotation_next_transition(ring,now):
    rotation_inventory(ring,now)
    return min((t for key in ring.keys.values() for t in (key.starts,key.ends) if t>now),default=None)

def rotation_coverage(ring,start,end):
    if type(start) is not int or type(end) is not int or not 0<=start<end: raise ValueError('Invalid interval')
    covered=start;gaps=[]
    for a,b in sorted((key.starts,key.ends) for key in ring.keys.values() if key.ends>start and key.starts<end):
        a=max(a,start);b=min(b,end)
        if a>covered:gaps.append((covered,a))
        covered=max(covered,b)
    if covered<end:gaps.append((covered,end))
    return tuple(gaps)

def rotation_require_coverage(ring,start,end):
    if rotation_coverage(ring,start,end): raise ValueError('Key rotation coverage gap')
    return True

def rotation_signature_header(ring,key_id,body,timestamp,*,max_bytes=1048576):
    from .webhook_replay_window import signing_digest
    if rotation_key_status(ring,key_id,timestamp)!='active': raise ValueError('Inactive signing key')
    return 'kid='+key_id+',t='+str(timestamp)+',v1='+signing_digest(body,timestamp,ring.keys[key_id].secret,max_bytes=max_bytes)

def parse_rotation_header(header):
    from .webhook_replay_window import parse_signature_header
    if not isinstance(header,str) or len(header)>2048: raise ValueError('Invalid signature header')
    fields={}
    for part in header.split(','):
        name,sep,value=part.strip().partition('=')
        if not sep or name in fields: raise ValueError('Invalid header')
        fields[name]=value
    if set(fields)!={'kid','t','v1'} or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}',fields['kid']): raise ValueError('Invalid header')
    timestamp,signature=parse_signature_header('t='+fields['t']+',v1='+fields['v1'])
    return fields['kid'],timestamp,signature

def verify_rotation_header(ring,body,header,*,now,max_bytes=1048576):
    try:
        key,timestamp,sig=parse_rotation_header(header)
        return ring.verify(key,body,timestamp,sig,now=now,max_bytes=max_bytes)
    except (ValueError,TypeError,OverflowError):return False

def verify_rotation_and_claim(ring,leases,provider,body,header,*,now,event_id_from_body,ttl=7200):
    from .webhook_replay_window import claim_provider_event
    if type(ttl) is not int or not 2*ring.tolerance<=ttl<=86400 or not callable(event_id_from_body):raise ValueError('Invalid replay policy')
    if not verify_rotation_header(ring,body,header,now=now):return False
    return claim_provider_event(leases,provider,event_id_from_body(body),ttl=ttl)
