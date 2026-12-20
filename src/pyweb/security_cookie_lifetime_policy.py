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
