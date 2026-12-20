"""Resolve registered external redirect destinations without accepting user URLs."""
import re
from urllib.parse import urlsplit,urlencode,urlunsplit
from .security_redirect_origin_policy import RedirectPolicy
class RedirectDestinations:
    def __init__(self,policy,destinations):
        if not isinstance(policy,RedirectPolicy) or not isinstance(destinations,dict) or not 1<=len(destinations)<=100:
            raise ValueError("Invalid redirect registry")
        self.destinations={}
        for name,entry in destinations.items():
            if not isinstance(name,str) or not re.fullmatch(r"[a-zA-Z0-9_.-]{1,64}",name) or not isinstance(entry,tuple) or len(entry)!=2:
                raise ValueError("Invalid redirect entry")
            url,fields=entry
            p=urlsplit(policy.validate(url))
            if p.query or p.fragment or not re.fullmatch(r"/[A-Za-z0-9_./~-]*",p.path) or "//" in p.path or any(x in (".","..") for x in p.path.split("/")):
                raise ValueError("Invalid fixed destination")
            if not isinstance(fields,tuple) or len(fields)>20 or any(not isinstance(k,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",k) for k in fields) or len(set(fields))!=len(fields):
                raise ValueError("Invalid query allowlist")
            self.destinations[name]=(p,fields)
    def resolve(self,name,params=None):
        if not isinstance(name,str) or name not in self.destinations:
            raise ValueError("Unknown redirect destination")
        p,fields=self.destinations[name]
        params={} if params is None else params
        if not isinstance(params,dict) or not params.keys()<=set(fields) or any(not isinstance(v,str) or len(v)>512 or any(ord(c)<32 or ord(c)==127 for c in v) for v in params.values()):
            raise ValueError("Invalid redirect parameters")
        query=urlencode([(k,params[k]) for k in fields if k in params])
        if len(query)>2048: raise ValueError("Redirect query too large")
        return urlunsplit(p._replace(query=query))
