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

    @staticmethod
    def format_origin(origin):
        scheme,host,port=origin
        if ":" in host:host="["+host+"]"
        return scheme+"://"+host+(":"+str(port) if port!=443 else "")

    def allowed_origins(self):
        return tuple(sorted(self.format_origin(origin) for origin in self.origins))

    def permits(self,url):
        try:self.check(url);return True
        except (ValueError,PermissionError):return False

    def require_all(self,urls):
        if not isinstance(urls,(tuple,list)) or len(urls)>100:raise ValueError("Invalid URL selection")
        return tuple(self.check(url) for url in urls)

    def restrict(self,origins):
        narrowed=OriginPolicy(origins)
        if not narrowed.origins<=self.origins:raise PermissionError("Origin expansion forbidden")
        return narrowed

    def same_origin(self,left,right):
        return self.origin(self.check(left))==self.origin(self.check(right))

    def origin_report(self,url):
        origin=self.origin(url)
        return {"origin":self.format_origin(origin),"allowed":origin in self.origins}

    def prepare_request(self,method,url,**kwargs):
        import re
        if not isinstance(method,str) or not re.fullmatch(r"[A-Z][A-Z0-9_-]{0,19}",method):raise ValueError("Invalid method")
        if kwargs.get("follow_redirects") not in (None,False):raise ValueError("Redirects forbidden")
        if "headers" in kwargs:
            headers=kwargs["headers"]
            if not isinstance(headers,dict) or any(not isinstance(k,str) or k.lower() in ("host",":authority") for k in headers):raise ValueError("Host override forbidden")
        return method,self.check(url),{**kwargs,"follow_redirects":False}

    def request_checked(self,client,method,url,**kwargs):
        method,url,options=self.prepare_request(method,url,**kwargs)
        return client.request(method,url,**options)

    def request_many(self,client,requests):
        if not isinstance(requests,(list,tuple)) or not 1<=len(requests)<=100:raise ValueError("Invalid request batch")
        prepared=[]
        for entry in requests:
            if not isinstance(entry,dict) or not {"method","url"}<=entry.keys():raise ValueError("Invalid request")
            prepared.append(self.prepare_request(**entry))
        return tuple(client.request(method,url,**options) for method,url,options in prepared)

