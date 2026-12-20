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
