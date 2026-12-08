from urllib.parse import urlsplit

class OriginPolicy:
    def __init__(self,origins):
        self.origins=frozenset(self.origin(value,base=True) for value in origins)
        if not self.origins: raise ValueError("Expected allowed origins")
    @staticmethod
    def origin(url,*,base=False):
        if not isinstance(url,str) or any(ord(c)<33 or ord(c)>126 for c in url) or "\\" in url: raise ValueError("Invalid URL")
        parsed=urlsplit(url)
        if parsed.scheme!="https" or not parsed.hostname or parsed.username is not None or parsed.password is not None or parsed.fragment:raise ValueError("HTTPS origin required")
        if base and (parsed.path not in ("","/") or parsed.query):raise ValueError("Expected origin")
        return (parsed.scheme,parsed.hostname.lower(),parsed.port or 443)
    def check(self,url):
        if self.origin(url) not in self.origins: raise PermissionError("Origin not allowed")
        return url
    def request(self,client,method,url,**kwargs):
        if kwargs.get("follow_redirects"):raise ValueError("Redirects forbidden")
        kwargs["follow_redirects"]=False
        return client.request(method,self.check(url),**kwargs)
