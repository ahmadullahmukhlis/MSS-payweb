from dataclasses import dataclass

@dataclass(frozen=True)
class CacheControlPolicy:
    max_age: int | None = None
    private: bool = True
    no_store: bool = False
    must_revalidate: bool = False

    def __post_init__(self):
        if self.max_age is not None and (type(self.max_age) is not int or not 0 <= self.max_age <= 31536000):
            raise ValueError("Invalid max_age")

    def header(self) -> str:
        if self.no_store:
            return "no-store"
        directives = ["private" if self.private else "public"]
        if self.max_age is not None:
            directives.append(f"max-age={self.max_age}")
        if self.must_revalidate:
            directives.append("must-revalidate")
        return ", ".join(directives)

    def with_age(self,seconds):
        from dataclasses import replace
        return replace(self,max_age=seconds)

    def public(self):
        from dataclasses import replace
        return replace(self,private=False)

    def without_storage(self):
        from dataclasses import replace
        return replace(self,no_store=True)

    def revalidate(self,enabled=True):
        from dataclasses import replace
        if type(enabled) is not bool: raise ValueError('Invalid revalidation flag')
        return replace(self,must_revalidate=enabled)

    def allows_storage(self,*,shared=False):
        if type(shared) is not bool: raise ValueError('Invalid cache type')
        return not self.no_store and not (shared and self.private)

    def fresh(self,age,*,shared=False):
        if type(age) is not int or age<0: raise ValueError('Invalid age')
        return self.allows_storage(shared=shared) and self.max_age is not None and age<self.max_age

    def remaining(self,age):
        if type(age) is not int or age<0: raise ValueError('Invalid age')
        return None if self.max_age is None else max(0,self.max_age-age)

    def apply(self,response):
        response.headers['Cache-Control']=self.header()
        return response

    def as_dict(self):
        return {'max_age':self.max_age,'private':self.private,'no_store':self.no_store,'must_revalidate':self.must_revalidate}

    @classmethod
    def from_dict(cls,value):
        if not isinstance(value,dict) or set(value)!={'max_age','private','no_store','must_revalidate'} or any(type(value[k]) is not bool for k in ('private','no_store','must_revalidate')): raise ValueError('Invalid cache document')
        return cls(**value)

def parse_cache_policy(value):
    if not isinstance(value,str) or len(value)>4096: raise ValueError("Invalid cache policy")
    directives={}
    for part in value.split(","):
        name,sep,arg=part.strip().lower().partition("=")
        if name not in ("public","private","no-store","must-revalidate","max-age") or name in directives: raise ValueError("Unsupported or duplicate directive")
        if name=="max-age":
            if not sep or not arg.isascii() or not arg.isdecimal() or len(arg)>8: raise ValueError("Invalid max age")
            directives[name]=int(arg)
        else:
            if sep: raise ValueError("Unexpected directive value")
            directives[name]=True
    if "public" in directives and "private" in directives: raise ValueError("Conflicting cache visibility")
    return CacheControlPolicy(directives.get("max-age"),"public" not in directives,"no-store" in directives,"must-revalidate" in directives)

def cache_policy_from_headers(values):
    from itertools import islice
    if isinstance(values,(str,bytes)): raise ValueError("Expected headers")
    rows=tuple(islice(values,33))
    if len(rows)>32 or any(not isinstance(v,str) for v in rows): raise ValueError("Invalid cache headers")
    return parse_cache_policy(",".join(rows)) if rows else None

def cache_policy_restrict(left,right):
    if not isinstance(left,CacheControlPolicy) or not isinstance(right,CacheControlPolicy): raise TypeError("Expected policy")
    ages=[v for v in (left.max_age,right.max_age) if v is not None]
    return CacheControlPolicy(min(ages) if ages else None,left.private or right.private,left.no_store or right.no_store,left.must_revalidate or right.must_revalidate)

def cache_policy_decision(policy,age,*,shared=False):
    return {"store":policy.allows_storage(shared=shared),"fresh":policy.fresh(age,shared=shared),"remaining":policy.remaining(age),"revalidate":policy.must_revalidate}

def cache_policy_authenticated(policy):
    if not isinstance(policy,CacheControlPolicy): raise TypeError("Expected policy")
    return CacheControlPolicy(policy.max_age,True,policy.no_store,policy.must_revalidate)

def cache_policy_for_status(policy,status):
    from .http_status_classification import status_class
    status_class(status)
    if status>=400: return policy.without_storage()
    return policy

def cache_policy_apply(response,policy,*,authenticated=False):
    if type(authenticated) is not bool: raise ValueError("Invalid authentication flag")
    chosen=cache_policy_for_status(cache_policy_authenticated(policy) if authenticated else policy,response.status_code)
    if chosen.no_store:
        from .http_no_store_dependency import apply_no_store
        return apply_no_store(response)
    return chosen.apply(response)

def cache_policy_report(response,age,*,shared=False):
    policy=cache_policy_from_headers(response.headers.getlist("Cache-Control"))
    return None if policy is None else cache_policy_decision(policy,age,shared=shared)

def cache_policy_dependency(policy):
    if not isinstance(policy,CacheControlPolicy): raise TypeError("Expected policy")
    from fastapi import Response
    def dependency(response:Response):
        policy.apply(response)
    return dependency

def cache_policy_compare(left,right):
    if not isinstance(left,CacheControlPolicy) or not isinstance(right,CacheControlPolicy): raise TypeError("Expected policy")
    a,b=left.as_dict(),right.as_dict()
    return {k:(a[k],b[k]) for k in a if a[k]!=b[k]}
