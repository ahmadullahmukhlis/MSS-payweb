from urllib.parse import urlsplit
from itertools import islice

class OriginPolicy:
    def __init__(self,origins):
        if isinstance(origins,(str,bytes)):raise ValueError("Expected origin collection")
        raw=tuple(islice(origins,101))
        if not 1<=len(raw)<=100:raise ValueError("Invalid origin count")
        self.origins=frozenset(self.origin(value,base=True) for value in raw)
    @staticmethod
    def origin(url,*,base=False):
        if not isinstance(url,str) or not 1<=len(url)<=8192 or any(ord(c)<33 or ord(c)>126 for c in url) or "\\" in url:raise ValueError("Invalid URL")
        parsed=urlsplit(url)
        if parsed.scheme!="https" or not parsed.hostname or parsed.username is not None or parsed.password is not None or "#" in url or "%" in parsed.netloc or parsed.port==0 or parsed.netloc.endswith(":"):raise ValueError("HTTPS origin required")
        if base and (parsed.path not in ("","/") or "?" in url):raise ValueError("Expected origin")
        return (parsed.scheme,parsed.hostname.lower(),443 if parsed.port is None else parsed.port)
    def check(self,url):
        if self.origin(url) not in self.origins:raise PermissionError("Origin not allowed")
        return url
    def request(self,client,method,url,**kwargs):
        if "follow_redirects" in kwargs and kwargs["follow_redirects"] is not False:raise ValueError("Redirects forbidden")
        kwargs["follow_redirects"]=False
        return client.request(method,self.check(url),**kwargs)
