from urllib.parse import urlsplit

def origin_port(origin):
    if not isinstance(origin,str) or len(origin)>2048 or '\\' in origin or any(c.isspace() or ord(c)<32 or ord(c)==127 for c in origin): raise ValueError("Invalid origin")
    p=urlsplit(origin)
    if p.scheme not in ("http","https") or not p.hostname or p.username is not None or p.password is not None or p.path not in ("","/") or p.query or p.fragment: raise ValueError("Invalid origin")
    port=p.port
    if port==0 or p.netloc.endswith(':'): raise ValueError("Invalid port")
    return port if port is not None else (443 if p.scheme=="https" else 80)


def origin_parts(origin):
    port=origin_port(origin);p=urlsplit(origin)
    if '%' in p.netloc or not p.hostname.isascii(): raise ValueError('Invalid hostname')
    return p.scheme,p.hostname.lower(),port


def canonical_origin(origin):
    scheme,host,port=origin_parts(origin)
    if ':' in host: host='['+host+']'
    return f'{scheme}://{host}'+('' if port==(443 if scheme=='https' else 80) else f':{port}')


def same_origin(left,right):
    return origin_parts(left)==origin_parts(right)


def origin_with_port(origin,port):
    scheme,host,_=origin_parts(origin)
    if type(port) is not int or not 1<=port<=65535: raise ValueError('Invalid port')
    if ':' in host: host='['+host+']'
    return canonical_origin(f'{scheme}://{host}:{port}')


def origin_with_scheme(origin,scheme):
    _,host,_=origin_parts(origin)
    if scheme not in ('http','https'): raise ValueError('Invalid scheme')
    if ':' in host: host='['+host+']'
    return canonical_origin(f'{scheme}://{host}')


def origin_inventory(origins):
    from itertools import islice
    if isinstance(origins,(str,bytes)): raise ValueError('Expected origins')
    rows=tuple(islice(origins,101))
    if not 1<=len(rows)<=100: raise ValueError('Invalid origins')
    return tuple(dict.fromkeys(map(canonical_origin,rows)))


def origin_allowed(origin,origins):
    allowed=origin_inventory(origins)
    try: return canonical_origin(origin) in allowed
    except ValueError: return False


def origin_require(origin,origins):
    if not origin_allowed(origin,origins): raise PermissionError('Origin not allowed')
    return canonical_origin(origin)


def origin_changes(before,after):
    a,b=map(lambda x:set(origin_inventory(x)),(before,after))
    return {'added':tuple(sorted(b-a)),'removed':tuple(sorted(a-b))}


def origin_port_groups(origins):
    result={}
    for v in origin_inventory(origins): result.setdefault(origin_port(v),[]).append(v)
    return {k:tuple(v) for k,v in result.items()}
