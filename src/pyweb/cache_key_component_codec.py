import base64
import json
import hashlib
import re

def _validate(parts):
    if not isinstance(parts,(list,tuple)) or any(type(p) is not str for p in parts): raise ValueError('Expected string components')
    return list(parts)

def key_encode(parts):
    return base64.urlsafe_b64encode(json.dumps(_validate(parts),ensure_ascii=False,separators=(',',':')).encode()).decode().rstrip('=')


def key_decode(key):
    if not re.fullmatch(r'[A-Za-z0-9_-]+',key): raise ValueError('Invalid key')
    raw=base64.b64decode(key+'='*(-len(key)%4),altchars=b'-_',validate=True)
    parts=_validate(json.loads(raw))
    if key_encode(parts)!=key: raise ValueError('Noncanonical key')
    return parts


def key_extend(key,*parts):
    return key_encode(key_decode(key)+list(parts))


def key_parent(key):
    parts=key_decode(key)
    return key_encode(parts[:-1]) if parts else None


def key_depth(key):
    return len(key_decode(key))


def key_has_prefix(key,prefix):
    parts=key_decode(key); p=_validate(prefix)
    return parts[:len(p)]==p


def key_digest(parts):
    return hashlib.sha256(key_encode(parts).encode('ascii')).hexdigest()


def key_require_length(key,limit):
    key_decode(key)
    if type(limit) is not int or limit<1 or len(key)>limit: raise ValueError('Key length exceeded')
    return key


def key_leaf(key):
    parts=key_decode(key)
    return parts[-1] if parts else None


def key_replace_leaf(key,value):
    parts=key_decode(key)
    if not parts: raise ValueError('Empty key')
    return key_encode(parts[:-1]+[value])

def key_ancestors(key):
    parts=key_decode(key)
    return tuple(key_encode(parts[:i]) for i in range(len(parts)))

def key_relative(key,prefix):
    parts=key_decode(key); prefix=_validate(prefix)
    if parts[:len(prefix)]!=prefix: raise ValueError("Prefix mismatch")
    return parts[len(prefix):]

def key_rebase(key,source,target):
    return key_encode(_validate(target)+key_relative(key,source))

def key_common_prefix(keys):
    from itertools import islice
    parts=[key_decode(k) for k in islice(keys,1001)]
    if not parts or len(parts)>1000: raise ValueError("Invalid key inventory")
    return key_encode([v[0] for v in __import__("itertools").takewhile(lambda row:len(set(row))==1,zip(*parts))])

def key_partition(key,partitions):
    if type(partitions) is not int or not 1<=partitions<=65536: raise ValueError("Invalid partition count")
    return int(key_digest(key_decode(key)),16)%partitions

def key_bounded_encode(parts,*,maximum=250,max_components=32):
    parts=_validate(parts)
    if type(max_components) is not int or not 1<=max_components<=1000 or len(parts)>max_components: raise ValueError("Component budget exceeded")
    return key_require_length(key_encode(parts),maximum)

def key_decode_bounded(key,*,maximum=250,max_components=32):
    if not isinstance(key,str) or type(maximum) is not int or not 1<=maximum<=65536 or len(key)>maximum: raise ValueError("Key exceeds budget")
    parts=key_decode(key)
    if type(max_components) is not int or not 1<=max_components<=1000 or len(parts)>max_components: raise ValueError("Component budget exceeded")
    return parts

def key_scope(namespace,parts):
    if not isinstance(namespace,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",namespace): raise ValueError("Invalid namespace")
    return key_encode([namespace,*_validate(parts)])

def key_require_scope(key,namespace):
    return key_relative(key,[namespace])

def key_group_by_parent(keys):
    result={}
    for key in keys: result.setdefault(key_parent(key),[]).append(key)
    return {k:tuple(v) for k,v in result.items()}
