from dataclasses import dataclass

@dataclass(frozen=True)
class CookiePolicy:
    name:str
    secure:bool=True
    httponly:bool=True
    samesite:str="lax"
    path:str="/"
    domain:str|None=None
    def __post_init__(self):
        if not self.name or any(not(c.isascii() and (c.isalnum() or c in "_-")) for c in self.name):raise ValueError("Invalid cookie name")
        if type(self.secure) is not bool or type(self.httponly) is not bool or self.samesite not in ("lax","strict","none"):raise ValueError("Invalid cookie settings")
        if self.samesite=="none" and not self.secure:raise ValueError("SameSite=None requires Secure")
        if self.name.startswith("__Secure-") and not self.secure:raise ValueError("Secure prefix requires Secure")
        if self.name.startswith("__Host-") and (not self.secure or self.path!="/" or self.domain is not None):raise ValueError("Invalid host cookie")
        if not self.path.startswith("/") or any(c in self.path for c in ";\r\n"):raise ValueError("Invalid path")
        if self.domain is not None and (not self.domain or any(not(c.isascii() and (c.isalnum() or c in ".-")) for c in self.domain)):raise ValueError("Invalid domain")
    def set(self,response,value,*,max_age):
        if type(max_age) is not int or max_age<1:raise ValueError("Invalid max age")
        response.set_cookie(self.name,value,max_age=max_age,secure=self.secure,httponly=self.httponly,samesite=self.samesite,path=self.path,domain=self.domain)
