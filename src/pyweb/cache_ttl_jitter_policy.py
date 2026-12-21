import hashlib
def jittered_ttl(key,ttl,spread,*,namespace=None):
    if not isinstance(key,str) or not key or type(ttl) is not int or type(spread) is not int or not 0<=spread<ttl or ttl>31536000: raise ValueError("Invalid TTL policy")
    if namespace is not None:
        if not isinstance(namespace,str) or not namespace or len(namespace)>256:raise ValueError("Invalid namespace")
        import json
        key=json.dumps([namespace,key],ensure_ascii=True,separators=(",",":"))
    offset=int.from_bytes(hashlib.sha256(key.encode()).digest()[:8],"big")%(2*spread+1)-spread
    return ttl+offset

def jitter_bounds(ttl,spread):
    jittered_ttl('validation',ttl,spread)
    return ttl-spread,ttl+spread

def jitter_offset(key,ttl,spread,*,namespace=None):
    return jittered_ttl(key,ttl,spread,namespace=namespace)-ttl

def jitter_inventory(keys,ttl,spread,*,namespace=None):
    jittered_ttl('validation',ttl,spread,namespace=namespace)
    if not isinstance(keys,(tuple,list)) or len(keys)>1000 or any(not isinstance(k,str) or not 1<=len(k)<=1024 for k in keys) or len(set(keys))!=len(keys): raise ValueError('Invalid key inventory')
    return {k:jittered_ttl(k,ttl,spread,namespace=namespace) for k in keys}

def jitter_groups(keys,ttl,spread,*,namespace=None):
    groups={}
    for key,value in jitter_inventory(keys,ttl,spread,namespace=namespace).items(): groups.setdefault(value,[]).append(key)
    return {v:tuple(groups[v]) for v in sorted(groups)}

def jitter_report(keys,ttl,spread,*,namespace=None):
    rows=jitter_inventory(keys,ttl,spread,namespace=namespace)
    return {'count':len(rows),'minimum':min(rows.values(),default=None),'maximum':max(rows.values(),default=None),'ttls':rows}

def jitter_expirations(keys,ttl,spread,*,now,namespace=None):
    from datetime import datetime,timedelta,timezone
    if not isinstance(now,datetime) or now.utcoffset() is None: raise ValueError('Aware timestamp required')
    return {k:now.astimezone(timezone.utc)+timedelta(seconds=v) for k,v in jitter_inventory(keys,ttl,spread,namespace=namespace).items()}

def jitter_percentage(key,ttl,basis_points,*,namespace=None):
    if type(basis_points) is not int or not 0<=basis_points<10000: raise ValueError('Invalid spread percentage')
    jittered_ttl(key,ttl,0,namespace=namespace)
    return jittered_ttl(key,ttl,ttl*basis_points//10000,namespace=namespace)

def jitter_clamped(key,ttl,spread,*,minimum,maximum,namespace=None):
    if type(minimum) is not int or type(maximum) is not int or not 1<=minimum<=maximum: raise ValueError('Invalid bounds')
    return min(maximum,max(minimum,jittered_ttl(key,ttl,spread,namespace=namespace)))

def jitter_factory(ttl,spread,*,namespace=None):
    jittered_ttl('validation',ttl,spread,namespace=namespace)
    return lambda key:jittered_ttl(key,ttl,spread,namespace=namespace)

def jitter_due_keys(keys,ttl,spread,*,started,now,namespace=None):
    from datetime import datetime,timezone
    if not isinstance(now,datetime) or now.utcoffset() is None: raise ValueError('Aware timestamp required')
    return tuple(k for k,v in jitter_expirations(keys,ttl,spread,now=started,namespace=namespace).items() if v<=now.astimezone(timezone.utc))
