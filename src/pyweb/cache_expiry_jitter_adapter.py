import secrets
class JitteredCache:
    def __init__(self,cache,*,spread=10,randbelow=secrets.randbelow):
        if type(spread) is not int or not 0<=spread<=3600 or not callable(randbelow): raise ValueError("Invalid jitter policy")
        self.cache,self.spread,self.randbelow=cache,spread,randbelow
    def put(self,key,value,ttl=60):
        if type(ttl) is not int or not 1<=ttl<=2**31-1: raise ValueError("Invalid TTL")
        limit=min(self.spread,ttl-1)+1
        jitter=self.randbelow(limit)
        if type(jitter) is not int or not 0<=jitter<limit: raise ValueError("Invalid random jitter")
        return self.cache.put(key,value,ttl-jitter)
    def get(self,key,default=None): return self.cache.get(key,default)
    def forget(self,key): return self.cache.forget(key)

    def ttl_bounds(self,ttl):
        if type(ttl) is not int or not 1<=ttl<=2**31-1:raise ValueError("Invalid TTL")
        return max(1,ttl-self.spread),ttl

    def sample_ttl(self,ttl):
        low,high=self.ttl_bounds(ttl)
        offset=self.randbelow(high-low+1)
        if type(offset) is not int or not 0<=offset<=high-low:raise ValueError("Invalid jitter source")
        return high-offset

    def with_spread(self,spread):
        return JitteredCache(self.cache,spread=spread,randbelow=self.randbelow)

    def put_sampled(self,key,value,ttl=60):
        effective=self.sample_ttl(ttl)
        self.cache.put(key,value,effective)
        return effective

    def put_many(self,values,ttl=60):
        if not isinstance(values,dict) or len(values)>1000 or any(not isinstance(k,str) or not k for k in values):raise ValueError("Invalid batch")
        plan={key:self.sample_ttl(ttl) for key in values}
        for key,effective in plan.items():self.cache.put(key,values[key],effective)
        return plan

    def put_with_ttls(self,values):
        if not isinstance(values,dict) or len(values)>1000 or any(not isinstance(k,str) or not k for k in values):raise ValueError("Invalid batch")
        plan={key:self.sample_ttl(ttl) for key,(value,ttl) in values.items()}
        for key,effective in plan.items():self.cache.put(key,values[key][0],effective)
        return plan

    def get_many(self,keys,default=None):
        if not isinstance(keys,(list,tuple)) or len(keys)>1000 or any(not isinstance(k,str) or not k for k in keys) or len(set(keys))!=len(keys):raise ValueError("Invalid keys")
        return {key:self.get(key,default) for key in keys}

    def forget_many(self,keys):
        if not isinstance(keys,(tuple,list)) or len(keys)>1000 or any(not isinstance(k,str) or not k for k in keys) or len(set(keys))!=len(keys):raise ValueError("Invalid keys")
        return {key:self.forget(key) for key in keys}

    def expiry_window(self,ttl,now):
        if type(now) is not int or now<0:raise ValueError("Invalid clock")
        low,high=self.ttl_bounds(ttl)
        return now+low,now+high

    def ttl_samples(self,ttl,count):
        if type(count) is not int or not 1<=count<=1000:raise ValueError("Invalid sample count")
        return tuple(self.sample_ttl(ttl) for _ in range(count))

def jitter_stable_ttl(cache,key,ttl,*,salt="default"):
    import hashlib,json
    if not isinstance(key,str) or not key or len(key)>1024 or not isinstance(salt,str) or not 1<=len(salt)<=128:raise ValueError("Invalid jitter key")
    low,high=cache.ttl_bounds(ttl)
    digest=hashlib.sha256(json.dumps([salt,key],separators=(",",":")).encode()).digest()
    return high-int.from_bytes(digest[:8],"big")%(high-low+1)

def jitter_stable_plan(cache,ttls,*,salt="default"):
    if not isinstance(ttls,dict) or len(ttls)>1000:raise ValueError("Invalid plan")
    return {k:jitter_stable_ttl(cache,k,v,salt=salt) for k,v in ttls.items()}

def jitter_stable_put(cache,key,value,ttl,*,salt="default"):
    effective=jitter_stable_ttl(cache,key,ttl,salt=salt)
    cache.cache.put(key,value,effective)
    return effective

def _jitter_batch_rows(cache,values,salt):
    if not isinstance(values,dict) or len(values)>1000:raise ValueError("Invalid batch")
    if any(not isinstance(v,(list,tuple)) or len(v)!=2 for v in values.values()):raise ValueError("Expected value and TTL")
    rows={k:tuple(v) for k,v in values.items()}
    return rows,jitter_stable_plan(cache,{k:v[1] for k,v in rows.items()},salt=salt)


def jitter_stable_batch(cache,values,*,salt="default"):
    rows,plan=_jitter_batch_rows(cache,values,salt)
    for k,ttl in plan.items():cache.cache.put(k,rows[k][0],ttl)
    return plan

def jitter_plan_histogram(plan):
    from collections import Counter
    if not isinstance(plan,dict) or any(type(v) is not int or v<1 for v in plan.values()):raise ValueError("Invalid plan")
    return dict(sorted(Counter(plan.values()).items()))

def jitter_plan_peak(plan):
    return max(jitter_plan_histogram(plan).values(),default=0)

def jitter_plan_report(plan):
    return {"keys":len(plan),"minimum":min(plan.values(),default=None),"maximum":max(plan.values(),default=None),"peak":jitter_plan_peak(plan)}

def jitter_plan_require_peak(plan,maximum):
    if type(maximum) is not int or maximum<1:raise ValueError("Invalid peak")
    if jitter_plan_peak(plan)>maximum:raise RuntimeError("Expiry concentration exceeded")
    return plan

def jitter_refresh_candidates(plan,*,now,created,within=30):
    if any(type(v) is not int or v<0 for v in (now,created,within)) or now<created:raise ValueError("Invalid window")
    jitter_plan_histogram(plan)
    return tuple(k for k,v in sorted(plan.items(),key=lambda row:row[1]) if created+v<=now+within)

def jitter_authorized_batch(cache,values,*,actor,authorize,salt="default"):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize):raise PermissionError("Cache write denied")
    rows,plan=_jitter_batch_rows(cache,values,salt)
    if any(sync_call(authorize,actor,k) is not True for k in rows):raise PermissionError("Cache write denied")
    for k,ttl in plan.items():cache.cache.put(k,rows[k][0],ttl)
    return plan


class AsyncJitteredCache:
    """Jitter individual TTLs before awaiting native async backend writes.

    Batch plans are fully validated before the first write. Backend failures
    can leave a partially written batch; this adapter does not claim atomicity.
    """
    def __init__(self,cache,*,spread=10,randbelow=secrets.randbelow):
        if any(not callable(getattr(cache,name,None)) for name in ("get","put","forget")):
            raise TypeError("Expected async cache backend")
        self.cache=cache
        self.policy=JitteredCache(cache,spread=spread,randbelow=randbelow)

    async def _call(self,name,*args):
        from inspect import isawaitable
        result=getattr(self.cache,name)(*args)
        if not isawaitable(result):
            raise TypeError("Expected async cache backend")
        return await result

    @staticmethod
    def _key(key):
        if not isinstance(key,str) or not 1<=len(key)<=512:
            raise ValueError("Invalid key")
        return key

    async def get(self,key,default=None):
        return await self._call("get",self._key(key),default)

    async def forget(self,key):
        return await self._call("forget",self._key(key))

    async def put(self,key,value,ttl=60):
        self._key(key)
        return await self._call("put",key,value,self.policy.sample_ttl(ttl))

    async def put_stable(self,key,value,ttl=60,*,salt="default"):
        self._key(key)
        effective=jitter_stable_ttl(self.policy,key,ttl,salt=salt)
        await self._call("put",key,value,effective)
        return effective

    async def put_many(self,values,*,salt=None,actor=None,authorize=None):
        from inspect import isawaitable
        if not isinstance(values,dict) or len(values)>500:
            raise ValueError("Invalid batch")
        rows=dict(values)
        for key,row in rows.items():
            self._key(key)
            if not isinstance(row,(tuple,list)) or len(row)!=2:
                raise ValueError("Expected value and TTL")
            self.policy.ttl_bounds(row[1])
        rows={k:tuple(v) for k,v in rows.items()}
        if authorize is not None:
            if actor is None or not callable(authorize):
                raise PermissionError("Cache write denied")
            for key in rows:
                decision=authorize(actor,key)
                if isawaitable(decision):
                    decision=await decision
                if decision is not True:
                    raise PermissionError("Cache write denied")
        plan={k:self.policy.sample_ttl(v[1]) if salt is None else
              jitter_stable_ttl(self.policy,k,v[1],salt=salt) for k,v in rows.items()}
        for key,ttl in plan.items():
            await self._call("put",key,rows[key][0],ttl)
        return plan
