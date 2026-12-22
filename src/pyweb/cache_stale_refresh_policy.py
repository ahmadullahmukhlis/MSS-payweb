import time

class StaleCache:
    def __init__(self,cache,*,clock=time.time):
        if not callable(clock):raise ValueError("Invalid clock")
        self.cache,self.clock=cache,clock
    def _now(self):
        now=self.clock()
        if type(now) not in (int,float) or not 0<=now<2**53:raise ValueError("Invalid clock")
        return now
    @staticmethod
    def _lifetime(fresh_seconds,stale_seconds):
        if type(fresh_seconds) is not int or type(stale_seconds) is not int or min(fresh_seconds,stale_seconds)<1 or fresh_seconds+stale_seconds>2592000:raise ValueError("Invalid lifetime")
    def put(self,key,value,*,fresh_seconds,stale_seconds):
        self._lifetime(fresh_seconds,stale_seconds)
        now=self._now()
        self.cache.put(key,{"value":value,"fresh_until":now+fresh_seconds,"expires":now+fresh_seconds+stale_seconds},fresh_seconds+stale_seconds)
    def read(self,key):
        record=self.cache.get(key)
        now=self._now()
        if not isinstance(record,dict) or not {"value","fresh_until","expires"}<=record.keys():return "miss",None
        fresh,expires=record["fresh_until"],record["expires"]
        if any(type(v) not in (int,float) or not 0<=v<=2**54 for v in (fresh,expires)) or fresh>=expires or now>=expires:return "miss",None
        return ("fresh" if now<fresh else "stale"),record["value"]
    def refresh(self,key,loader,*,fresh_seconds,stale_seconds,stale_on_error=False):
        self._lifetime(fresh_seconds,stale_seconds)
        if not callable(loader) or type(stale_on_error) is not bool:raise ValueError("Invalid refresh policy")
        try:value=loader()
        except Exception:
            if stale_on_error:
                state,value=self.read(key)
                if state=="stale":return value
            raise
        self.put(key,value,fresh_seconds=fresh_seconds,stale_seconds=stale_seconds)
        return value

    def state(self,key):
        return self.read(key)[0]

    def has(self,key):
        return self.state(key)!='miss'

    def fresh(self,key):
        return self.state(key)=='fresh'

    def stale(self,key):
        return self.state(key)=='stale'

    def get(self,key,default=None,*,allow_stale=True):
        if type(allow_stale) is not bool: raise TypeError('Expected boolean')
        state,value=self.read(key)
        return value if state=='fresh' or (state=='stale' and allow_stale) else default

    def forget(self,key):
        return self.cache.forget(key)

    def read_many(self,keys):
        if not isinstance(keys,(list,tuple)) or len(keys)>100 or len(set(keys))!=len(keys): raise ValueError('Invalid cache selection')
        return {key:self.read(key) for key in keys}

    def get_many(self,keys,default=None,*,allow_stale=True):
        if type(allow_stale) is not bool: raise TypeError('Expected boolean')
        return {key:value if state=='fresh' or (state=='stale' and allow_stale) else default for key,(state,value) in self.read_many(keys).items()}

    def remember(self,key,loader,*,fresh_seconds,stale_seconds,stale_on_error=False):
        from .orm_tools import sync_call
        self._lifetime(fresh_seconds,stale_seconds)
        if not callable(loader) or type(stale_on_error) is not bool: raise ValueError('Invalid loader')
        state,value=self.read(key)
        if state=='fresh': return value
        return self.refresh(key,lambda:sync_call(loader),fresh_seconds=fresh_seconds,stale_seconds=stale_seconds,stale_on_error=stale_on_error)

    def refresh_many(self,loaders,*,fresh_seconds,stale_seconds):
        from .orm_tools import sync_call
        self._lifetime(fresh_seconds,stale_seconds)
        if not isinstance(loaders,dict) or len(loaders)>100 or any(not callable(fn) for fn in loaders.values()): raise ValueError('Invalid loaders')
        values={key:sync_call(fn) for key,fn in loaders.items()}
        for key,value in values.items(): self.put(key,value,fresh_seconds=fresh_seconds,stale_seconds=stale_seconds)
        return values

def validate_lifetimes(fresh_seconds,stale_seconds):
    if any(type(v) is not int or v<1 for v in (fresh_seconds,stale_seconds)) or fresh_seconds+stale_seconds>2592000:raise ValueError("Invalid lifetimes")
    return fresh_seconds,stale_seconds

def validate_record(record):
    import math
    if not isinstance(record,dict) or set(record)!={"value","fresh_until","expires"} or any(type(record[k]) not in (float,int) or not math.isfinite(record[k]) for k in ("fresh_until","expires")) or record["fresh_until"]>=record["expires"]:raise ValueError("Invalid stale record")
    return record

def record_status(record,now):
    import math
    if type(now) not in (int,float) or not math.isfinite(now):raise ValueError("Invalid clock")
    if record is None:return "miss"
    row=validate_record(record)
    return "miss" if now>=row["expires"] else "fresh" if now<row["fresh_until"] else "stale"

def read_checked(stale,key):
    row=stale.cache.get(key);state=record_status(row,stale.clock())
    return state,None if state=="miss" else row["value"]

def put_checked(stale,key,value,*,fresh_seconds,stale_seconds):
    validate_lifetimes(fresh_seconds,stale_seconds)
    now=stale.clock();record=validate_record({"value":value,"fresh_until":now+fresh_seconds,"expires":now+fresh_seconds+stale_seconds})
    stale.cache.put(key,record,fresh_seconds+stale_seconds)
    return value

def remaining_lifetime(stale,key):
    row=stale.cache.get(key);now=stale.clock();state=record_status(row,now)
    return {"state":state,"fresh":max(0,row["fresh_until"]-now) if row else 0,"total":max(0,row["expires"]-now) if row else 0}

def refresh_locked(stale,key,loader,*,lock,fresh_seconds,stale_seconds):
    validate_lifetimes(fresh_seconds,stale_seconds)
    if not callable(loader):raise TypeError("Loader required")
    with lock:
        state,value=read_checked(stale,key)
        if state=="fresh":return value
        return put_checked(stale,key,loader(),fresh_seconds=fresh_seconds,stale_seconds=stale_seconds)

def refresh_or_stale(stale,key,loader,*,lock,fresh_seconds,stale_seconds,fallback_errors):
    if not isinstance(fallback_errors,tuple) or not fallback_errors or any(not isinstance(e,type) or not issubclass(e,Exception) for e in fallback_errors):raise ValueError("Explicit fallback errors required")
    try:return refresh_locked(stale,key,loader,lock=lock,fresh_seconds=fresh_seconds,stale_seconds=stale_seconds)
    except fallback_errors:
        state,value=read_checked(stale,key)
        if state in ("fresh","stale"):return value
        raise

def lookup_many(stale,keys):
    if not isinstance(keys,(list,tuple)) or len(keys)>100 or any(not isinstance(k,str) or not k for k in keys):raise ValueError("Invalid key selection")
    return {k:read_checked(stale,k) for k in dict.fromkeys(keys)}

def freshness_report(stale,keys):
    from collections import Counter
    rows=lookup_many(stale,keys)
    return {"count":len(rows),"states":dict(Counter(s for s,v in rows.values()))}

def fresh_keys(stale,keys):
    return tuple(k for k,(s,v) in lookup_many(stale,keys).items() if s=='fresh')

def stale_keys(stale,keys):
    return tuple(k for k,(s,v) in lookup_many(stale,keys).items() if s=='stale')

def missing_cache_keys(stale,keys):
    return tuple(k for k,(s,v) in lookup_many(stale,keys).items() if s=='miss')

def refresh_candidates(stale,keys):
    return tuple(k for k,(s,v) in lookup_many(stale,keys).items() if s!='fresh')

def serve_inventory(stale,keys,*,allow_stale=True):
    if type(allow_stale) is not bool: raise ValueError('Invalid stale policy')
    return {k:v for k,(s,v) in lookup_many(stale,keys).items() if s=='fresh' or (allow_stale and s=='stale')}

def lifetime_inventory(stale,keys):
    lookup_many(stale,keys)
    return {k:remaining_lifetime(stale,k) for k in dict.fromkeys(keys)}

def refresh_inventory_report(stale,keys):
    rows=lookup_many(stale,keys)
    return {'fresh':tuple(k for k,(s,v) in rows.items() if s=='fresh'),'stale':tuple(k for k,(s,v) in rows.items() if s=='stale'),'missing':tuple(k for k,(s,v) in rows.items() if s=='miss')}

def refresh_selected(stale,loaders,*,fresh_seconds,stale_seconds):
    from .orm_tools import sync_call
    validate_lifetimes(fresh_seconds,stale_seconds)
    if not isinstance(loaders,dict) or len(loaders)>100 or any(not isinstance(k,str) or not k or not callable(fn) for k,fn in loaders.items()): raise ValueError('Invalid loaders')
    keys=refresh_candidates(stale,list(loaders))
    values={k:sync_call(loaders[k]) for k in keys}
    for k,v in values.items(): put_checked(stale,k,v,fresh_seconds=fresh_seconds,stale_seconds=stale_seconds)
    return values

def require_fresh_inventory(stale,keys):
    rows=lookup_many(stale,keys)
    if any(s!='fresh' for s,v in rows.values()): raise LookupError('Fresh cache value required')
    return {k:v for k,(s,v) in rows.items()}

def record_remaining(record,now):
    state=record_status(record,now)
    return {'state':state,'fresh':max(0,record['fresh_until']-now) if record else 0,'total':max(0,record['expires']-now) if record else 0}

def stale_snapshot_inventory(stale,keys):
    if not isinstance(keys,(list,tuple)) or len(keys)>100 or len(set(keys))!=len(keys) or any(not isinstance(k,str) or not k for k in keys): raise ValueError('Invalid keys')
    now=stale._now();result={}
    for key in keys:
        row=stale.cache.get(key);state=record_status(row,now)
        result[key]={'state':state,'value':None if state=='miss' else row['value'],'remaining':record_remaining(row,now)['total']}
    return result

def stale_refresh_plan(stale,keys,*,minimum_remaining=0):
    from math import isfinite
    if type(minimum_remaining) not in (float,int) or not isfinite(minimum_remaining) or minimum_remaining<0: raise ValueError('Invalid remaining lifetime')
    rows=stale_snapshot_inventory(stale,keys)
    return tuple(k for k,v in rows.items() if v['state']!='fresh' or v['remaining']<minimum_remaining)

def stale_refresh_budget(stale,keys,*,maximum,minimum_remaining=0):
    if type(maximum) is not int or not 0<=maximum<=100: raise ValueError('Invalid refresh budget')
    rows=stale_refresh_plan(stale,keys,minimum_remaining=minimum_remaining)
    if len(rows)>maximum: raise ValueError('Refresh budget exceeded')
    return rows

def stale_refresh_validated(stale,key,loader,validate,*,fresh_seconds,stale_seconds):
    from .orm_tools import sync_call
    validate_lifetimes(fresh_seconds,stale_seconds)
    if not callable(loader) or not callable(validate): raise TypeError('Expected callbacks')
    value=sync_call(loader)
    if sync_call(validate,value) is not True: raise ValueError('Invalid cache value')
    return put_checked(stale,key,value,fresh_seconds=fresh_seconds,stale_seconds=stale_seconds)

def stale_refresh_batch_validated(stale,loaders,validate,*,fresh_seconds,stale_seconds,maximum=100):
    from .orm_tools import sync_call
    validate_lifetimes(fresh_seconds,stale_seconds)
    if not isinstance(loaders,dict) or len(loaders)>100 or any(not callable(v) for v in loaders.values()) or not callable(validate): raise ValueError('Invalid loaders')
    keys=stale_refresh_budget(stale,list(loaders),maximum=maximum);values={k:sync_call(loaders[k]) for k in keys}
    if any(sync_call(validate,k,v) is not True for k,v in values.items()): raise ValueError('Cache value rejected')
    for k,v in values.items(): put_checked(stale,k,v,fresh_seconds=fresh_seconds,stale_seconds=stale_seconds)
    return values

def stale_require_lifetime(stale,key,minimum):
    from math import isfinite
    if type(minimum) not in (float,int) or not isfinite(minimum) or minimum<0: raise ValueError('Invalid lifetime')
    row=stale_snapshot_inventory(stale,[key])[key]
    if row['state']=='miss' or row['remaining']<minimum: raise LookupError('Cache lifetime insufficient')
    return row['value']

def stale_authorized_read(stale,key,*,actor,authorize,allow_stale=False):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor,key) is not True: raise PermissionError('Cache read denied')
    if type(allow_stale) is not bool: raise ValueError('Invalid stale policy')
    state,value=read_checked(stale,key)
    if state=='miss' or state=='stale' and not allow_stale: raise LookupError('Cache value unavailable')
    return value

def stale_inventory_counts(stale,keys):
    from collections import Counter
    return dict(Counter(v['state'] for v in stale_snapshot_inventory(stale,keys).values()))

def stale_inventory_require_fresh(stale,keys,*,minimum_remaining=0):
    rows=stale_snapshot_inventory(stale,keys)
    from math import isfinite
    if type(minimum_remaining) not in (int,float) or not isfinite(minimum_remaining) or minimum_remaining<0: raise ValueError('Invalid lifetime')
    if any(v['state']!='fresh' or v['remaining']<minimum_remaining for v in rows.values()): raise LookupError('Fresh inventory required')
    return {k:v['value'] for k,v in rows.items()}

def stale_refresh_plan_report(stale,keys,*,minimum_remaining=0):
    rows=stale_snapshot_inventory(stale,keys);plan=stale_refresh_plan(stale,keys,minimum_remaining=minimum_remaining)
    return {'count':len(rows),'refresh':plan,'remaining':{k:v['remaining'] for k,v in rows.items()}}
