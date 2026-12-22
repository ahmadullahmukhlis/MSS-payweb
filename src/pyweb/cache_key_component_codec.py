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
