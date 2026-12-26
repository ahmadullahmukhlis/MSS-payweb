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

def jitter_validate_policy(ttl,spread,*,maximum=31536000):
    lo,hi=jitter_bounds(ttl,spread)
    if type(maximum) is not int or not 1<=maximum<=31536000 or hi>maximum: raise ValueError('TTL exceeds maximum')
    return {'ttl':ttl,'spread':spread,'minimum':lo,'maximum':hi}

def jitter_bounded_inventory(keys,ttl,spread,*,maximum=31536000,namespace=None):
    jitter_validate_policy(ttl,spread,maximum=maximum)
    return jitter_inventory(keys,ttl,spread,namespace=namespace)

def jitter_capacity_report(keys,ttl,spread,*,capacity,namespace=None):
    if type(capacity) is not int or capacity<1: raise ValueError('Invalid capacity')
    groups=jitter_groups(keys,ttl,spread,namespace=namespace)
    return {'peak':max(map(len,groups.values()),default=0),'overloaded':tuple(k for k,v in groups.items() if len(v)>capacity),'capacity':capacity}

def jitter_require_capacity(keys,ttl,spread,*,capacity,namespace=None):
    report=jitter_capacity_report(keys,ttl,spread,capacity=capacity,namespace=namespace)
    if report['overloaded']: raise ValueError('Expiry capacity exceeded')
    return jitter_inventory(keys,ttl,spread,namespace=namespace)

def jitter_remaining_inventory(keys,ttl,spread,*,started,now,namespace=None):
    from datetime import datetime,timezone
    if not isinstance(now,datetime) or now.utcoffset() is None: raise ValueError('Aware clock required')
    return {k:max(0,(v-now.astimezone(timezone.utc)).total_seconds()) for k,v in jitter_expirations(keys,ttl,spread,now=started,namespace=namespace).items()}

def jitter_expiring_between(keys,ttl,spread,*,started,lower,upper,namespace=None):
    from datetime import datetime,timezone
    if any(not isinstance(v,datetime) or v.utcoffset() is None for v in (lower,upper)):raise ValueError("Invalid interval")
    lower,upper=(v.astimezone(timezone.utc) for v in (lower,upper))
    if lower>=upper:raise ValueError("Invalid interval")
    return tuple(k for k,v in jitter_expirations(keys,ttl,spread,now=started,namespace=namespace).items() if lower<=v<upper)

def jitter_policy_document(ttl,spread,*,namespace=None,maximum=31536000):
    jitter_validate_policy(ttl,spread,maximum=maximum);jittered_ttl('validation',ttl,spread,namespace=namespace)
    return {'ttl':ttl,'spread':spread,'namespace':namespace,'maximum':maximum}

def jitter_from_document(document):
    if not isinstance(document,dict) or set(document)!={'ttl','spread','namespace','maximum'}: raise ValueError('Invalid document')
    row=jitter_policy_document(**document)
    return jitter_factory(row['ttl'],row['spread'],namespace=row['namespace'])

def jitter_policy_digest(document):
    import json
    jitter_from_document(document)
    return hashlib.sha256(json.dumps(document,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def jitter_policy_delta(keys,before,after):
    a,b=map(jitter_from_document,(before,after))
    rows=jitter_inventory(keys,1,0)
    return {k:b(k)-a(k) for k in rows}
