"""Preserve cookie scope when issuing and clearing configured cookies."""
from .security_cookie_policy_contract import CookiePolicy
class CookieLifetime:
    def __init__(self,policy,*,maximum_age=86400):
        if not isinstance(policy,CookiePolicy) or type(maximum_age) is not int or not 1<=maximum_age<=34560000:
            raise ValueError("Invalid cookie lifetime")
        self.policy,self.maximum_age=policy,maximum_age
    def issue(self,response,value,*,age):
        if type(age) is not int or not 1<=age<=self.maximum_age or not isinstance(value,str) or not 1<=len(value)<=2048 or any(ord(c)<33 or ord(c)>126 for c in value):
            raise ValueError("Invalid cookie issuance")
        self.policy.set(response,value,max_age=age)
        return response
    def clear(self,response):
        p=self.policy
        response.delete_cookie(p.name,path=p.path,domain=p.domain,secure=p.secure,httponly=p.httponly,samesite=p.samesite)
        return response


def validate_age(lifetime,age):
    if not isinstance(lifetime,CookieLifetime) or type(age) is not int or not 1<=age<=lifetime.maximum_age: raise ValueError('Invalid cookie age')
    return age


def cookie_age_remaining(lifetime,issued_at,now,age):
    validate_age(lifetime,age)
    if any(type(v) is not int or v<0 for v in (issued_at,now)) or now<issued_at: raise ValueError('Invalid cookie clock')
    return max(0,issued_at+age-now)


def cookie_expired(lifetime,issued_at,now,age):
    return cookie_age_remaining(lifetime,issued_at,now,age)==0


def cookie_renewal_due(lifetime,issued_at,now,age,*,within=60):
    if type(within) is not int or within<0: raise ValueError('Invalid renewal window')
    return 0<cookie_age_remaining(lifetime,issued_at,now,age)<=within


def cookie_lifetime_with_maximum(lifetime,maximum_age):
    if not isinstance(lifetime,CookieLifetime): raise TypeError('Expected lifetime')
    return CookieLifetime(lifetime.policy,maximum_age=maximum_age)


def cookie_issue_until(lifetime,response,value,*,now,deadline):
    if type(now) is not int or type(deadline) is not int or not 0<=now<deadline: raise ValueError('Invalid deadline')
    return lifetime.issue(response,value,age=validate_age(lifetime,deadline-now))


def cookie_lifetime_report(lifetime):
    if not isinstance(lifetime,CookieLifetime): raise TypeError('Expected lifetime')
    p=lifetime.policy
    return {'name':p.name,'path':p.path,'secure':p.secure,'httponly':p.httponly,'maximum_age':lifetime.maximum_age}


def issue_cookie_batch(response,entries):
    if not isinstance(entries,(tuple,list)) or not 1<=len(entries)<=32: raise ValueError('Invalid cookie batch')
    from starlette.responses import Response
    staged=Response();names=set()
    for lifetime,value,age in entries:
        validate_age(lifetime,age)
        if lifetime.policy.name in names: raise ValueError('Duplicate cookie')
        names.add(lifetime.policy.name);lifetime.issue(staged,value,age=age)
    response.raw_headers.extend((k,v) for k,v in staged.raw_headers if k.lower()==b'set-cookie')
    return response


def clear_cookie_batch(response,lifetimes):
    if not isinstance(lifetimes,(tuple,list)) or not 1<=len(lifetimes)<=32 or any(not isinstance(v,CookieLifetime) for v in lifetimes) or len({v.policy.name for v in lifetimes})!=len(lifetimes): raise ValueError('Invalid cookie batch')
    for lifetime in lifetimes: lifetime.clear(response)
    return response


def cookie_rotate(lifetime,response,value,*,age,authorize):
    from .orm_tools import sync_call
    if not callable(authorize) or sync_call(authorize) is not True: raise PermissionError('Cookie rotation denied')
    return lifetime.issue(response,value,age=validate_age(lifetime,age))
