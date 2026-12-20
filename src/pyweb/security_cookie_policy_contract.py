from dataclasses import dataclass
import re
@dataclass(frozen=True)
class CookiePolicy:
    name:str
    secure:bool=True
    httponly:bool=True
    samesite:str="lax"
    path:str="/"
    domain:str|None=None
    def __post_init__(self):
        if not isinstance(self.name,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}",self.name): raise ValueError("Invalid cookie name")
        if type(self.secure) is not bool or type(self.httponly) is not bool or self.samesite not in ("lax","strict","none"): raise ValueError("Invalid cookie settings")
        if not isinstance(self.path,str) or not self.path.startswith("/") or len(self.path)>1024 or any(not 32<=ord(c)<127 or c==";" for c in self.path): raise ValueError("Invalid path")
        if self.samesite=="none" and not self.secure: raise ValueError("SameSite=None requires Secure")
        if self.name.lower().startswith("__secure-") and not self.secure: raise ValueError("Secure prefix requires Secure")
        if self.name.lower().startswith("__host-") and (not self.secure or self.path!="/" or self.domain is not None): raise ValueError("Invalid host cookie")
        if self.domain is not None:
            if not isinstance(self.domain,str) or len(self.domain)>254: raise ValueError("Invalid domain")
            labels=self.domain.removeprefix(".").split(".")
            if any(not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?",label) for label in labels): raise ValueError("Invalid domain")
    def set(self,response,value,*,max_age):
        if type(max_age) is not int or not 1<=max_age<=2**31-1: raise ValueError("Invalid max age")
        if not isinstance(value,str) or len(value)>4096 or any(not 32<=ord(c)<127 for c in value): raise ValueError("Invalid cookie value")
        response.set_cookie(self.name,value,max_age=max_age,secure=self.secure,httponly=self.httponly,samesite=self.samesite,path=self.path,domain=self.domain)
    def delete(self,response):
        response.delete_cookie(self.name,path=self.path,domain=self.domain,secure=self.secure,httponly=self.httponly,samesite=self.samesite)

def validate_cookie_value(value):
    if not isinstance(value,str) or not 1<=len(value)<=2048 or any(not (ord(c)==33 or 35<=ord(c)<=43 or 45<=ord(c)<=58 or 60<=ord(c)<=91 or 93<=ord(c)<=126) for c in value):
        raise ValueError("Invalid cookie value")
    return value

def validate_max_age(max_age):
    if type(max_age) is not int or not 1<=max_age<=31536000:
        raise ValueError("Invalid cookie age")
    return max_age

def cookie_options(policy):
    return {"secure":policy.secure,"httponly":policy.httponly,"samesite":policy.samesite,"path":policy.path,"domain":policy.domain}

def set_checked(policy,response,value,*,max_age):
    policy.set(response,validate_cookie_value(value),max_age=validate_max_age(max_age))
    return response

def delete_cookie(policy,response):
    response.delete_cookie(policy.name,**cookie_options(policy))
    return response

def session_policy(name="__Host-session",*,samesite="lax"):
    if samesite not in ("lax","strict"):
        raise ValueError("Invalid session policy")
    return CookiePolicy(name,secure=True,httponly=True,samesite=samesite)

def policy_report(policy):
    return {"secure":policy.secure,"httponly":policy.httponly,"host_only":policy.domain is None,"same_site":policy.samesite,"root_path":policy.path=="/"}

def require_session_policy(policy):
    if not policy.secure or not policy.httponly or policy.domain is not None or policy.path!="/" or policy.samesite not in ("lax","strict"):
        raise ValueError("Insecure session cookie policy")
    return policy

def cookie_attributes(response,name):
    from http.cookies import SimpleCookie
    rows=[]
    for header in response.headers.getlist("set-cookie"):
        parsed=SimpleCookie();parsed.load(header)
        if name in parsed:
            morsel=parsed[name]
            rows.append({k:morsel[k] for k in ("secure","httponly","samesite","path","domain","max-age")})
    return tuple(rows)

def assert_cookie_policy(response,policy):
    rows=cookie_attributes(response,policy.name)
    if len(rows)!=1:
        raise AssertionError("Expected one cookie")
    row=rows[0]
    if bool(row["secure"])!=policy.secure or bool(row["httponly"])!=policy.httponly or row["samesite"].lower()!=policy.samesite or row["path"]!=policy.path or row["domain"]!=(policy.domain or ""):
        raise AssertionError("Cookie policy mismatch")
    return response
