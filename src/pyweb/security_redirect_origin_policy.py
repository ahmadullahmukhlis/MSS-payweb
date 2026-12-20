from urllib.parse import urlsplit
from itertools import islice
class RedirectPolicy:
    def __init__(self,origins):
        if isinstance(origins,(str,bytes)):raise ValueError("Expected origin collection")
        raw=tuple(islice(origins,101))
        if not 1<=len(raw)<=100:raise ValueError("Invalid origin count")
        self.origins=frozenset(self.origin(value,strict=True) for value in raw)
    @staticmethod
    def origin(value,strict=False):
        if not isinstance(value,str) or not 1<=len(value)<=8192 or any(ord(c)<=32 or ord(c)==127 for c in value) or chr(92) in value:raise ValueError("Invalid URL")
        p=urlsplit(value)
        if p.scheme!="https" or not p.hostname or p.username is not None or p.password is not None or "%" in p.netloc or p.port==0 or p.netloc.endswith(":"):raise ValueError("HTTPS origin required")
        if not p.hostname.isascii():raise ValueError("ASCII host required")
        if strict and (p.path not in ("","/") or "?" in value or "#" in value):raise ValueError("Origin required")
        return (p.scheme,p.hostname.lower(),443 if p.port is None else p.port)
    def validate(self,url):
        if self.origin(url) not in self.origins:raise ValueError("Redirect origin not allowed")
        return url
