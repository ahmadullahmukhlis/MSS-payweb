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
        return self.request_checked(client,method,url,**kwargs)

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
            if not isinstance(headers,dict) or len(headers)>100:
                raise ValueError("Invalid header inventory")
            seen=set()
            size=0
            for key,value in headers.items():
                if (not isinstance(key,str) or not re.fullmatch(r"[A-Za-z0-9!#$%&'*+.^_|~-]{1,128}",key)
                        or key.lower() in ("host","proxy-authorization") or key.lower() in seen
                        or not isinstance(value,str) or not value.isascii()
                        or any(ord(c)<32 or ord(c)==127 for c in value)):
                    raise ValueError("Invalid request headers")
                seen.add(key.lower())
                size+=len(key)+len(value)
                if size>65536:raise ValueError("Header budget exceeded")
            kwargs["headers"]=dict(headers)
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

    def as_document(self):
        return {"origins":list(self.allowed_origins())}

    @classmethod
    def from_document(cls,row):
        if not isinstance(row,dict) or set(row)!={"origins"} or not isinstance(row["origins"],list): raise ValueError("Invalid origin document")
        return cls(row["origins"])

    def intersect(self,other):
        if not isinstance(other,OriginPolicy): raise TypeError("Expected origin policy")
        return OriginPolicy(self.format_origin(v) for v in self.origins & other.origins)

    def url_inventory(self,urls):
        if not isinstance(urls,(list,tuple)) or len(urls)>100: raise ValueError("Invalid URL inventory")
        return tuple(self.origin_report(v) for v in urls)

    def request_plan(self,requests):
        if not isinstance(requests,(list,tuple)) or not 1<=len(requests)<=100: raise ValueError("Invalid request batch")
        result=[]
        for row in requests:
            if not isinstance(row,dict) or not {"method","url"}<=row.keys(): raise ValueError("Invalid request")
            result.append(self.prepare_request(**row))
        return tuple(result)

    async def async_request_checked(self,client,method,url,**kwargs):
        method,url,options=self.prepare_request(method,url,**kwargs)
        return await client.request(method,url,**options)

    async def async_request_many(self,client,requests):
        plan=self.request_plan(requests)
        results=[]
        for method,url,options in plan: results.append(await client.request(method,url,**options))
        return tuple(results)

    def require_origin(self,url,origin):
        if self.origin(self.check(url))!=self.origin(origin,base=True): raise PermissionError("Unexpected origin")
        return url

    def resolve_relative(self,origin,path):
        from urllib.parse import urljoin
        base=self.check(origin)
        self.origin(base,base=True)
        if not isinstance(path,str) or not path.startswith("/") or path.startswith("//") or "\\" in path: raise ValueError("Expected relative absolute path")
        return self.require_origin(urljoin(base,path),origin)

    def changes(self,other):
        if not isinstance(other,OriginPolicy): raise TypeError("Expected origin policy")
        a,b=set(self.allowed_origins()),set(other.allowed_origins())
        return {"added":tuple(sorted(b-a)),"removed":tuple(sorted(a-b))}

def origin_path_rule(policy,origin,prefix,methods):
    import re
    policy.origin(origin,base=True);policy.check(origin)
    if not isinstance(prefix,str) or not prefix.startswith('/') or prefix.startswith('//') or any(c in prefix for c in ('?','#','\\','%')) or any(v in ('.','..') for v in prefix.split('/')): raise ValueError('Invalid path prefix')
    if isinstance(methods,str): raise ValueError('Invalid methods')
    values=tuple(islice(methods,21))
    if not values or len(values)>20 or any(not isinstance(m,str) or not re.fullmatch('[A-Z]{1,20}',m) for m in values): raise ValueError('Invalid methods')
    return (policy.origin(origin),prefix.rstrip('/') or '/',frozenset(values))

def origin_path_rules(policy,rules):
    rows=tuple(islice(rules,101))
    if not rows or len(rows)>100: raise ValueError('Invalid rule count')
    return tuple(origin_path_rule(policy,*r) for r in rows)

def _check_compiled_rules(policy,compiled,method,url):
    policy.check(url);p=urlsplit(url);path=p.path or '/'
    if '%' in path or any(v in ('.','..') for v in path.split('/')): raise ValueError('Ambiguous path')
    if not any(policy.origin(url)==o and method in methods and (prefix=='/' or path==prefix or path.startswith(prefix+'/')) for o,prefix,methods in compiled): raise PermissionError('Path or method denied')
    return url

def origin_path_check(policy,rules,method,url):
    return _check_compiled_rules(policy,origin_path_rules(policy,rules),method,url)

def origin_path_permits(policy,rules,method,url):
    try: origin_path_check(policy,rules,method,url);return True
    except (ValueError,PermissionError):return False

def origin_path_prepare(policy,rules,method,url,**options):
    origin_path_check(policy,rules,method,url)
    return policy.prepare_request(method,url,**options)

def origin_path_request(policy,rules,client,method,url,**options):
    m,u,opts=origin_path_prepare(policy,rules,method,url,**options)
    return client.request(m,u,**opts)

async def origin_path_async_request(policy,rules,client,method,url,**options):
    m,u,opts=origin_path_prepare(policy,rules,method,url,**options)
    return await client.request(m,u,**opts)

def origin_path_plan(policy,rules,requests):
    rows=tuple(islice(requests,101))
    if not rows or len(rows)>100: raise ValueError('Invalid request batch')
    compiled=origin_path_rules(policy,rules)
    result=[]
    for row in rows:
        if not isinstance(row,dict) or not {'method','url'}<=row.keys():
            raise ValueError('Invalid request entry')
        _check_compiled_rules(policy,compiled,row['method'],row['url'])
        result.append(policy.prepare_request(**row))
    return tuple(result)

def origin_path_batch(policy,rules,client,requests):
    return tuple(client.request(m,u,**opts) for m,u,opts in origin_path_plan(policy,rules,requests))

def origin_path_report(policy,rules,method,url):
    return {'origin':policy.format_origin(policy.origin(url)),'method':method,'allowed':origin_path_permits(policy,rules,method,url)}
