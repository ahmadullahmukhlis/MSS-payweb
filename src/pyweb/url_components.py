from urllib.parse import urlsplit,urlunsplit,parse_qsl,urlencode,quote,unquote
def query_pairs(url):return parse_qsl(urlsplit(url).query,keep_blank_values=True)
def query_values(url,key):return [v for k,v in query_pairs(url) if k==key]
def append_query(url,**values):
    p=urlsplit(url)
    return urlunsplit(p._replace(query=urlencode(query_pairs(url)+list(values.items()),doseq=True)))
def replace_query(url,**values):
    p=urlsplit(url)
    return urlunsplit(p._replace(query=urlencode([(k,v) for k,v in query_pairs(url) if k not in values]+list(values.items()),doseq=True)))
def remove_query(url,*names):
    p=urlsplit(url)
    return urlunsplit(p._replace(query=urlencode([(k,v) for k,v in query_pairs(url) if k not in names])))
def without_fragment(url):return urlunsplit(urlsplit(url)._replace(fragment=""))
def with_fragment(url,value):return urlunsplit(urlsplit(url)._replace(fragment=quote(value,safe="")))
def encode_segment(value):return quote(value,safe="")
def decode_segment(value):return unquote(value,errors="strict")
def origin(url):
    p=urlsplit(url)
    if p.scheme not in ("http","https") or not p.hostname or p.username is not None or p.password is not None:raise ValueError("Invalid HTTP origin")
    host=p.hostname.lower()
    if ":" in host:host="["+host+"]"
    port=p.port
    return p.scheme+"://"+host+(":"+str(port) if port and port!=(443 if p.scheme=="https" else 80) else "")
def same_origin(left,right):return origin(left)==origin(right)
def relative_target(url):
    if not isinstance(url,str) or any(ord(c)<32 or ord(c)==127 for c in url) or "\\" in url or not url.startswith("/") or url.startswith("//"):raise ValueError("Expected local path")
    p=urlsplit(url)
    if p.scheme or p.netloc or unquote(p.path).startswith("//") or "\\" in unquote(p.path):raise ValueError("Expected local path")
    return url

def strict_query_pairs(url,maximum=100):
    if type(maximum) is not int or not 1<=maximum<=1000:raise ValueError("Invalid query budget")
    import re
    query=urlsplit(url).query
    if re.search(r"%(?![0-9A-Fa-f]{2})",query):raise ValueError("Invalid percent escape")
    return parse_qsl(query,keep_blank_values=True,max_num_fields=maximum,errors="strict")

def unique_query(url,maximum=100):
    result={}
    for key,value in strict_query_pairs(url,maximum):
        if key in result:raise ValueError("Duplicate query parameter")
        result[key]=value
    return result

def query_without_empty(url):
    p=urlsplit(url)
    return urlunsplit(p._replace(query=urlencode([(k,v) for k,v in strict_query_pairs(url) if v!=""])))

def sorted_query(url):
    p=urlsplit(url)
    return urlunsplit(p._replace(query=urlencode(sorted(strict_query_pairs(url)))))

def select_query(url,names):
    p=urlsplit(url)
    names=frozenset(names)
    return urlunsplit(p._replace(query=urlencode([(k,v) for k,v in strict_query_pairs(url) if k in names])))

def query_counts(url):
    from collections import Counter
    return dict(Counter(k for k,v in strict_query_pairs(url)))

def require_query(url,key):
    values=[v for k,v in strict_query_pairs(url) if k==key]
    if len(values)!=1 or not values[0]:raise ValueError("Expected one nonempty query value")
    return values[0]

def path_and_query(url):
    p=urlsplit(url)
    return relative_target(urlunsplit(("","",p.path or "/",p.query,"")))

def origin_allowed(url,allowed):
    try:return origin(url) in {origin(v) for v in allowed}
    except (ValueError,TypeError):return False

def without_query(url):
    return urlunsplit(urlsplit(url)._replace(query=""))

def query_first(url, key, default=None):
    return next((v for k,v in strict_query_pairs(url) if k==key),default)

def query_last(url, key, default=None):
    return next((v for k,v in reversed(strict_query_pairs(url)) if k==key),default)

def query_has(url, key):
    return any(k==key for k,v in strict_query_pairs(url))

def query_all_keys(url):
    return tuple(dict.fromkeys(k for k,v in strict_query_pairs(url)))

def query_grouped(url):
    result={}
    for key,value in strict_query_pairs(url):
        result.setdefault(key,[]).append(value)
    return result

def query_reject_keys(url, names):
    names=frozenset(names)
    parts=urlsplit(url)
    return urlunsplit(parts._replace(query=urlencode([(k,v) for k,v in strict_query_pairs(url) if k not in names])))

def query_rename(url, old, new):
    if not isinstance(new,str) or not new: raise ValueError('Expected nonempty query name')
    pairs=strict_query_pairs(url)
    if old!=new and any(k==new for k,v in pairs) and any(k==old for k,v in pairs):
        raise ValueError('Query rename collision')
    return urlunsplit(urlsplit(url)._replace(query=urlencode([(new if k==old else k,v) for k,v in pairs])))

def query_map_values(url, key, callback):
    pairs=[]
    for name,value in strict_query_pairs(url):
        updated=callback(value) if name==key else value
        if not isinstance(updated,str): raise TypeError('Expected query string')
        pairs.append((name,updated))
    return urlunsplit(urlsplit(url)._replace(query=urlencode(pairs)))

def query_unique_pairs(url):
    return tuple(dict.fromkeys(strict_query_pairs(url)))

def query_defaults(url, **defaults):
    pairs=strict_query_pairs(url)
    existing={k for k,v in pairs}
    for key,value in defaults.items():
        if key not in existing:
            if not isinstance(value,str): raise TypeError('Expected query string')
            pairs.append((key,value))
    return urlunsplit(urlsplit(url)._replace(query=urlencode(pairs)))

def query_integer(url,key,*,minimum=None,maximum=None):
    import re
    v=require_query(url,key)
    if not re.fullmatch(r"-?[0-9]{1,18}",v): raise ValueError("Invalid integer")
    n=int(v)
    if minimum is not None and n<minimum or maximum is not None and n>maximum: raise ValueError("Integer outside bounds")
    return n

def query_boolean(url,key):
    v=require_query(url,key).lower()
    if v not in ("true","false","1","0"): raise ValueError("Invalid boolean")
    return v in ("true","1")

def query_choice(url,key,choices):
    v=require_query(url,key)
    if v not in choices: raise ValueError("Invalid choice")
    return v

def query_required_keys(url,keys):
    values=unique_query(url)
    keys=tuple(keys)
    if any(k not in values or not values[k] for k in keys): raise ValueError("Missing query field")
    return {k:values[k] for k in keys}

def query_allow_only(url,keys):
    pairs=strict_query_pairs(url)
    allowed=set(keys)
    if any(k not in allowed for k,v in pairs): raise ValueError("Unexpected query field")
    return pairs

def query_without_duplicates(url):
    return urlunsplit(urlsplit(url)._replace(query=urlencode(query_unique_pairs(url))))

def query_mask(url,keys,*,replacement='[redacted]'):
    selected=set(keys)
    return urlunsplit(urlsplit(url)._replace(query=urlencode([(k,replacement if k in selected else v) for k,v in strict_query_pairs(url)])))

def query_compare(left,right):
    from collections import Counter
    a,b=Counter(strict_query_pairs(left)),Counter(strict_query_pairs(right))
    return {"added":tuple((b-a).elements()),"removed":tuple((a-b).elements())}

def query_set_pairs(url,pairs):
    from itertools import islice
    rows=list(islice(pairs,1001))
    if len(rows)>1000 or any(not isinstance(p,(tuple,list)) or len(p)!=2 or any(not isinstance(x,str) for x in p) for p in rows): raise ValueError("Invalid pairs")
    return urlunsplit(urlsplit(url)._replace(query=urlencode(rows)))

def query_decimal(url,key):
    from decimal import Decimal
    import re
    v=require_query(url,key)
    if not re.fullmatch(r"-?[0-9]{1,18}(?:\.[0-9]{1,12})?",v): raise ValueError("Invalid decimal")
    return Decimal(v)