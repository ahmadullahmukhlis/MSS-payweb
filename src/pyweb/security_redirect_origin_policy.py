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

def redirect_origin_text(url):
    scheme,host,port=RedirectPolicy.origin(url)
    if ":" in host: host="["+host+"]"
    return scheme+"://"+host+(":"+str(port) if port!=443 else "")

def redirect_origins(policy):
    if not isinstance(policy,RedirectPolicy): raise TypeError("Expected redirect policy")
    return tuple(sorted(s+"://"+("["+h+"]" if ":" in h else h)+(":"+str(p) if p!=443 else "") for s,h,p in policy.origins))

def redirect_policy_union(left,right):
    return RedirectPolicy(tuple(dict.fromkeys((*redirect_origins(left),*redirect_origins(right)))))

def redirect_policy_intersection(left,right):
    common=set(redirect_origins(left))&set(redirect_origins(right))
    if not common: raise ValueError("No shared allowed origins")
    return RedirectPolicy(sorted(common))

def redirect_allowed(policy,url):
    try: policy.validate(url)
    except ValueError: return False
    return True

def redirect_require_path(policy,url,paths):
    from urllib.parse import unquote
    policy.validate(url)
    if not isinstance(paths,(list,tuple)) or not 1<=len(paths)<=100 or any(not isinstance(v,str) or not v.startswith("/") or v.startswith("//") or "?" in v or "#" in v or "\\" in v for v in paths): raise ValueError("Invalid paths")
    p=urlsplit(url)
    if p.fragment or "%" in p.path or p.path not in paths or any(v in (".","..") for v in p.path.split("/")): raise ValueError("Redirect path denied")
    return url

def redirect_require_query(policy,url,*,allowed,required=()):
    from urllib.parse import parse_qsl
    policy.validate(url)
    if not isinstance(allowed,(tuple,list)) or not isinstance(required,(tuple,list)) or len(allowed)>50 or not set(required)<=set(allowed): raise ValueError("Invalid query policy")
    p=urlsplit(url)
    if p.fragment: raise ValueError("Fragment not admitted")
    rows=parse_qsl(p.query,keep_blank_values=True,strict_parsing=True,max_num_fields=50)
    keys=[k for k,v in rows]
    if len(set(keys))!=len(keys) or not set(keys)<=set(allowed) or not set(required)<=set(keys): raise ValueError("Redirect query denied")
    return url

def redirect_callback(policy,url,*,paths,allowed_query=(),required_query=()):
    redirect_require_path(policy,url,paths)
    return redirect_require_query(policy,url,allowed=allowed_query,required=required_query)

def redirect_batch(policy,urls,*,maximum=100):
    if isinstance(urls,(str,bytes)) or type(maximum) is not int or not 1<=maximum<=1000: raise ValueError("Invalid batch")
    rows=tuple(islice(urls,maximum+1))
    if len(rows)>maximum: raise ValueError("Batch exceeds budget")
    return tuple(policy.validate(v) for v in rows)

def redirect_policy_diff(before,after):
    a,b=map(lambda p:set(redirect_origins(p)),(before,after))
    return {"added":tuple(sorted(b-a)),"removed":tuple(sorted(a-b))}
