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
