from functools import lru_cache
from threading import RLock

class NamedUrls:
    def __init__(self,app,*,max_entries=256):
        if type(max_entries) is not int or not 1<=max_entries<=4096:raise ValueError("Invalid cache capacity")
        self.app=app
        self._signature=None
        self._lock=RLock()
        self._cached=lru_cache(maxsize=max_entries)(self._resolve)
    def _resolve(self,name,params):
        return str(self.app.url_path_for(name,**dict(params)))
    def path(self,name,**params):
        return self.resolve(name,params)
    def resolve(self,name,params,*,cache=True):
        if not isinstance(name,str) or not 1<=len(name)<=200 or not isinstance(params,dict) or len(params)>64 or type(cache) is not bool or any(not isinstance(k,str) or not 1<=len(k)<=200 or type(v) not in (str,int) or (isinstance(v,str) and len(v)>4096) or (type(v) is int and not -(2**63)<=v<2**63) for k,v in params.items()):raise ValueError("Invalid route parameters")
        values=tuple(sorted(params.items()))
        with self._lock:
            signature=tuple((id(route),getattr(route,"name",None),getattr(route,"path",None)) for route in self.app.routes)
            if signature!=self._signature:
                self._cached.cache_clear()
                self._signature=signature
            return self._cached(name,values) if cache else self._resolve(name,values)
    def invalidate(self):
        with self._lock:self._cached.cache_clear()
    def stats(self):
        with self._lock:return self._cached.cache_info()

    def route_names(self):
        with self._lock: return tuple(dict.fromkeys(r.name for r in self.app.routes if getattr(r,"name",None)))

    def has_route(self,name):
        return name in self.route_names()

    def route_parameters(self,name):
        with self._lock:
            matches=[r for r in self.app.routes if getattr(r,"name",None)==name]
            if len(matches)!=1: raise ValueError("Unknown or ambiguous route")
            return tuple(getattr(matches[0],"param_convertors",{}))

    def resolve_checked(self,name,params,*,cache=True):
        if not isinstance(params,dict) or set(params)!=set(self.route_parameters(name)): raise ValueError("Route parameter mismatch")
        return self.resolve(name,params,cache=cache)

    def resolve_many(self,requests,*,cache=True):
        if not isinstance(requests,(list,tuple)) or len(requests)>100: raise ValueError("Invalid route batch")
        return tuple(self.resolve_checked(name,params,cache=cache) for name,params in requests)

    def path_query(self,name,params,query):
        from urllib.parse import urlencode
        from .url_components import relative_target
        if not isinstance(query,dict) or len(query)>100 or any(not isinstance(k,str) or type(v) not in (str,int) for k,v in query.items()): raise ValueError("Invalid query")
        path=relative_target(self.resolve_checked(name,params)); return path+("?" + urlencode(query) if query else "")

    def path_fragment(self,name,params,fragment):
        from urllib.parse import quote
        from .url_components import relative_target
        if not isinstance(fragment,str) or len(fragment)>1000: raise ValueError("Invalid fragment")
        return relative_target(self.resolve_checked(name,params))+"#"+quote(fragment,safe="")

    def absolute_path(self,name,params,origin):
        from .url_components import origin as normalize,relative_target
        from urllib.parse import urlsplit
        parsed=urlsplit(origin)
        if parsed.path not in ("","/") or parsed.query or parsed.fragment: raise ValueError("Expected origin only")
        return normalize(origin)+relative_target(self.resolve_checked(name,params))

    def warm(self,requests):
        return self.resolve_many(requests,cache=True)

    def cache_report(self):
        s=self.stats(); return {"hits":s.hits,"misses":s.misses,"capacity":s.maxsize,"size":s.currsize}


    def local_path(self,name,params,*,cache=True):
        """Resolve a path without allowing parameters to introduce URL delimiters."""
        from urllib.parse import unquote
        from .url_components import relative_target
        import re
        path=relative_target(self.resolve_checked(name,params,cache=cache))
        if "?" in path or "#" in path or re.search(r"%(?![0-9a-fA-F]{2})",path):
            raise ValueError("Expected path only")
        decoded=unquote(path,errors="strict")
        if (decoded.startswith("//") or any(c in decoded for c in ("\\","?","#"))
                or any(ord(c)<32 or ord(c)==127 for c in decoded)
                or any(v in (".","..") for v in decoded.split("/"))):
            raise ValueError("Invalid route path")
        return path

    def query_pairs_path(self,name,params,pairs,*,cache=True,max_chars=8192):
        """Preserve repeated query keys, blank values and caller-defined ordering."""
        from urllib.parse import urlencode
        if type(max_chars) is not int or not 1<=max_chars<=32768:
            raise ValueError("Invalid URL budget")
        if not isinstance(pairs,(tuple,list)) or len(pairs)>100:
            raise ValueError("Invalid query selection")
        rows=[]
        for pair in pairs:
            if not isinstance(pair,(tuple,list)) or len(pair)!=2:raise ValueError("Invalid query pair")
            key,value=pair
            if (not isinstance(key,str) or not 1<=len(key)<=200
                    or type(value) not in (str,int)
                    or isinstance(value,str) and len(value)>4096
                    or type(value) is int and not -(2**63)<=value<2**63):
                raise ValueError("Invalid query pair")
            if any(ord(c)<32 or ord(c)==127 for c in key+str(value)):
                raise ValueError("Invalid query text")
            rows.append((key,value))
        query=urlencode(rows)
        if len(query)>max_chars:raise ValueError("URL budget exceeded")
        result=self.local_path(name,params,cache=cache)+("?" + query if query else "")
        if len(result)>max_chars:raise ValueError("URL budget exceeded")
        return result

    def local_link(self,name,params,*,query=(),fragment=None,max_chars=8192,cache=True):
        from urllib.parse import quote
        if fragment is not None and (not isinstance(fragment,str) or len(fragment)>1000
                or any(ord(c)<32 or ord(c)==127 for c in fragment)):
            raise ValueError("Invalid fragment")
        result=self.query_pairs_path(name,params,query,cache=cache,max_chars=max_chars)
        if fragment is not None:result+="#"+quote(fragment,safe="")
        if len(result)>max_chars:raise ValueError("URL budget exceeded")
        return result

    def authorized_links(self,requests,*,actor,authorize,max_total_chars=65536):
        """Preauthorize all routes against an immutable input snapshot.

        The callback receives only the route name and its immutable parameters.
        Query and fragment data are validated independently. No cache entries
        are warmed until every link has been admitted and resolved.
        """
        from types import MappingProxyType
        from .orm_tools import sync_call
        if type(max_total_chars) is not int or not 1<=max_total_chars<=1048576:
            raise ValueError("Invalid link budget")
        if not isinstance(requests,(list,tuple)) or not 1<=len(requests)<=100:
            raise ValueError("Invalid link selection")
        if actor is None or not callable(authorize):raise PermissionError("Link denied")
        rows=[]
        for row in requests:
            if not isinstance(row,dict) or not {"name","params"}<=row.keys() or not row.keys()<={"name","params","query","fragment"}:
                raise ValueError("Invalid link")
            name=row["name"]
            if not isinstance(name,str) or not isinstance(row["params"],dict):
                raise ValueError("Invalid link")
            params=dict(row["params"])
            if any(not isinstance(k,str) or type(v) not in (str,int) for k,v in params.items()):
                raise ValueError("Invalid parameters")
            query=row.get("query",())
            if not isinstance(query,(list,tuple)) or len(query)>100:raise ValueError("Invalid query selection")
            if any(not isinstance(pair,(list,tuple)) or len(pair)!=2 or not isinstance(pair[0],str)
                   or type(pair[1]) not in (str,int) for pair in query):
                raise ValueError("Invalid query pair")
            rows.append((name,params,tuple(tuple(pair) for pair in query),row.get("fragment")))
        for name,params,_,_ in rows:
            if sync_call(authorize,actor,name,MappingProxyType(params)) is not True:
                raise PermissionError("Link denied")
        result=[]
        total=0
        for name,params,query,fragment in rows:
            link=self.local_link(name,params,query=query,fragment=fragment,cache=False)
            total+=len(link)
            if total>max_total_chars:raise ValueError("Link budget exceeded")
            result.append(link)
        return tuple(result)
