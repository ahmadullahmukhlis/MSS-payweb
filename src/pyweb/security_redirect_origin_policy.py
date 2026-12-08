from urllib.parse import urlsplit

class RedirectPolicy:
    def __init__(self,origins):
        self.origins=frozenset(self.origin(value,strict=True) for value in origins)
    @staticmethod
    def origin(value,strict=False):
        if not isinstance(value,str) or not value or any(ord(c)<=32 or ord(c)==127 for c in value) or "\\" in value:raise ValueError("Invalid URL")
        p=urlsplit(value)
        if p.scheme!="https" or not p.hostname or p.username is not None or p.password is not None:raise ValueError("HTTPS origin required")
        if not p.hostname.isascii():raise ValueError("ASCII host required")
        if strict and (p.path not in ("","/") or p.query or p.fragment):raise ValueError("Origin required")
        return (p.scheme,p.hostname.lower(),443 if p.port is None else p.port)
    def validate(self,url):
        if self.origin(url) not in self.origins:raise ValueError("Redirect origin not allowed")
        return url
