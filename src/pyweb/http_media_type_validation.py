import re
TOKEN=r"[!#$%&'*+.^_\x60|~0-9A-Za-z-]+"

def media_type(value):
    if not isinstance(value,str) or len(value)>1024 or any(ord(c)<32 or ord(c)==127 for c in value):
        raise ValueError("Invalid media type")
    head=value.split(";",1)[0].strip()
    if not re.fullmatch(TOKEN+"/"+TOKEN,head) or "*" in head:
        raise ValueError("Invalid media type")
    return head.lower()

def is_json(value):
    kind=media_type(value)
    major,minor=kind.split("/")
    return major=="application" and (minor=="json" or minor.endswith("+json"))

def media_components(value):
    return tuple(media_type(value).split('/',1))

def media_parameters(value):
    media_type(value)
    from email.message import Message
    m=Message();m['Content-Type']=value
    rows=m.get_params(unquote=True)[1:];result={}
    for k,v in rows:
        k=k.lower()
        if not re.fullmatch(TOKEN,k) or k in result or not isinstance(v,str) or any(ord(c)<32 or ord(c)==127 for c in v): raise ValueError('Invalid media parameter')
        result[k]=v
    return result

def media_charset(value,default=None):
    return media_parameters(value).get('charset',default)

def is_text(value):
    return media_components(value)[0]=='text'

def is_multipart(value):
    return media_components(value)[0]=='multipart'

def structured_suffix(value):
    subtype=media_components(value)[1]
    return subtype.rsplit('+',1)[-1] if '+' in subtype else None

def require_media_type(value,allowed):
    if not isinstance(allowed,(tuple,list)) or not 1<=len(allowed)<=100: raise ValueError('Invalid media allowlist')
    kind=media_type(value)
    if kind not in {media_type(v) for v in allowed}: raise ValueError('Unsupported media type')
    return kind

def require_utf8(value):
    kind=media_type(value);charset=media_charset(value,'utf-8')
    if charset.lower()!='utf-8': raise ValueError('UTF-8 required')
    return kind

def media_boundary(value):
    if not is_multipart(value): raise ValueError('Expected multipart media')
    boundary=media_parameters(value).get('boundary')
    if not isinstance(boundary,str) or not 1<=len(boundary)<=70 or not re.fullmatch(r"[0-9A-Za-z'()+_,./:=? -]*[0-9A-Za-z'()+_,./:=?-]",boundary): raise ValueError('Invalid multipart boundary')
    return boundary

def media_report(value):
    kind=media_type(value);return {'type':kind,'parameters':media_parameters(value),'json':is_json(kind),'suffix':structured_suffix(kind)}
