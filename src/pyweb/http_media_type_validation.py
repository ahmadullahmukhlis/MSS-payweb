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
    return major=="application" and (minor=="json" or (len(minor)>5 and minor.endswith("+json")))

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

def content_type_from_headers(values):
    from itertools import islice
    if isinstance(values,(str,bytes)): raise ValueError("Expected headers")
    rows=tuple(islice(values,2))
    if len(rows)>1: raise ValueError("Ambiguous Content-Type")
    if not rows: return None
    media_parameters(rows[0])
    return rows[0]

def content_type_from_scope(scope):
    from itertools import islice
    rows=tuple(islice(scope.get("headers",()),1001))
    if len(rows)>1000: raise ValueError("Header budget exceeded")
    return content_type_from_headers(v.decode("ascii") for k,v in rows if k.lower()==b"content-type")

def require_json_media(value):
    if not is_json(value): raise ValueError("JSON required")
    return require_utf8(value)

def media_header(kind,parameters=None):
    kind=media_type(kind)
    if parameters is None: return kind
    if not isinstance(parameters,dict) or len(parameters)>32: raise ValueError("Invalid media parameters")
    parts=[]
    for key,value in parameters.items():
        if not isinstance(key,str) or not re.fullmatch(TOKEN,key) or not isinstance(value,str) or not value.isascii() or any(ord(c)<32 or ord(c)==127 for c in value): raise ValueError("Invalid parameter")
        escaped=value.replace("\\","\\\\").replace('"','\\"')
        parts.append(f'{key.lower()}="{escaped}"')
    result="; ".join([kind,*parts])
    media_parameters(result)
    return result

def media_with_charset(kind,charset="utf-8"):
    return media_header(kind,{"charset":charset})

def media_matches(left,right):
    return media_type(left)==media_type(right)

def media_inventory(values):
    from itertools import islice
    if isinstance(values,(str,bytes)): raise ValueError("Expected inventory")
    rows=tuple(islice(values,101))
    if len(rows)>100: raise ValueError("Too many media types")
    return tuple(dict.fromkeys(map(media_type,rows)))

def media_allowed(value,allowed):
    choices=media_inventory(allowed)
    try: return media_type(value) in choices
    except ValueError: return False

def decode_json_media(value,body,*,maximum=1048576):
    from .json_serialization import strict_loads
    require_json_media(value)
    if not isinstance(body,bytes) or type(maximum) is not int or not 1<=maximum<=1048576 or len(body)>maximum: raise ValueError("Invalid JSON body budget")
    return strict_loads(body,max_bytes=maximum)

def media_dependency(allowed):
    from fastapi import Request,HTTPException
    allowed=media_inventory(allowed)
    def dependency(request:Request):
        try: return require_media_type(content_type_from_headers(request.headers.getlist("Content-Type")),allowed)
        except ValueError: raise HTTPException(415,"Unsupported media type") from None
    return dependency

def media_parameter_policy(value,*,required=(),allowed=None):
    from itertools import islice
    params=media_parameters(value)
    def keys(values):
        if isinstance(values,(str,bytes)): raise ValueError('Expected parameter names')
        rows=tuple(islice(values,33))
        if len(rows)>32 or any(not isinstance(k,str) or not re.fullmatch(TOKEN,k) for k in rows): raise ValueError('Invalid names')
        return {k.lower() for k in rows}
    need=keys(required)
    if not need<=params.keys() or allowed is not None and not params.keys()<=keys(allowed): raise ValueError('Parameter policy mismatch')
    return params

def media_require_parameter(value,key,expected):
    if not isinstance(key,str) or not re.fullmatch(TOKEN,key) or not isinstance(expected,str): raise ValueError('Invalid expectation')
    params=media_parameters(value)
    if params.get(key.lower())!=expected: raise ValueError('Parameter mismatch')
    return expected

def media_canonical_header(value):
    return media_header(media_type(value),dict(sorted(media_parameters(value).items())))

def media_exact_match(left,right):
    return media_type(left)==media_type(right) and media_parameters(left)==media_parameters(right)

def media_require_exact(value,expected):
    if not media_exact_match(value,expected): raise ValueError('Media mismatch')
    return media_canonical_header(value)

def media_require_json_parameters(value):
    require_json_media(value);media_parameter_policy(value,allowed=['charset'])
    return media_type(value)

def media_require_multipart_parameters(value):
    media_parameter_policy(value,required=['boundary'],allowed=['boundary'])
    return media_boundary(value)

def media_parameter_dependency(allowed,*,required=(),parameters=None):
    from fastapi import Request,HTTPException
    choices=media_inventory(allowed)
    if not choices: raise ValueError('Empty allowlist')
    def dependency(request:Request):
        try:
            value=content_type_from_headers(request.headers.getlist('content-type'))
            require_media_type(value,choices);media_parameter_policy(value,required=required,allowed=parameters)
            return media_canonical_header(value)
        except ValueError: raise HTTPException(415,'Unsupported media type') from None
    return dependency

def media_parameter_difference(left,right):
    a,b=map(media_parameters,(left,right))
    return {'added':{k:b[k] for k in b.keys()-a.keys()},'removed':{k:a[k] for k in a.keys()-b.keys()},'changed':{k:(a[k],b[k]) for k in a.keys()&b.keys() if a[k]!=b[k]}}

def media_json_body_contract(value,body,*,maximum=1048576):
    media_require_json_parameters(value)
    return decode_json_media(value,body,maximum=maximum)

def media_representation_policy(rules):
    if not isinstance(rules,dict) or not 1<=len(rules)<=100:raise ValueError('Invalid rules')
    out={}
    for kind,row in rules.items():
        k=media_type(kind)
        if k in out or not isinstance(row,dict) or set(row)!={'required','allowed'} or not isinstance(row['required'],dict) or not isinstance(row['allowed'],(list,tuple)) or len(row['allowed'])>32:raise ValueError('Invalid rule')
        names=tuple(row['allowed'])
        if any(not isinstance(v,str) or not re.fullmatch(TOKEN,v) or v!=v.lower() for v in names) or len(set(names))!=len(names) or not set(row['required'])<=set(names):raise ValueError('Invalid parameters')
        media_header(k,row['required']);out[k]={'required':dict(row['required']),'allowed':names}
    return out

def media_representation_validate(value,rules):
    policy=media_representation_policy(rules);kind=media_type(value)
    if kind not in policy:raise ValueError('Unsupported representation')
    r=policy[kind];params=media_parameter_policy(value,required=list(r['required']),allowed=r['allowed'])
    if any(params[k]!=v for k,v in r['required'].items()):raise ValueError('Parameter mismatch')
    return media_canonical_header(value)

def media_representation_accepts(value,rules):
    policy=media_representation_policy(rules)
    try:media_representation_validate(value,policy)
    except ValueError:return False
    return True

def media_representation_inventory(rules):
    return tuple(sorted(media_representation_policy(rules)))

def media_representation_digest(rules):
    import hashlib,json
    policy=media_representation_policy(rules)
    for row in policy.values():row['allowed']=sorted(row['allowed'])
    return hashlib.sha256(json.dumps(policy,sort_keys=True).encode()).hexdigest()

def media_representation_verify(rules,digest):
    import hmac
    if not isinstance(digest,str) or not hmac.compare_digest(media_representation_digest(rules),digest):raise ValueError('Policy mismatch')
    return media_representation_policy(rules)

def media_representation_batch(values,rules):
    from itertools import islice
    policy=media_representation_policy(rules);rows=tuple(islice(values,101))
    if len(rows)>100:raise ValueError('Too many values')
    return tuple(media_representation_validate(v,policy) for v in rows)

def media_representation_changes(before,after):
    a,b=map(media_representation_policy,(before,after))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def media_representation_dependency(rules):
    from fastapi import Request,HTTPException
    policy=media_representation_policy(rules)
    def dependency(request:Request):
        try:return media_representation_validate(content_type_from_headers(request.headers.getlist('content-type')),policy)
        except ValueError:raise HTTPException(415,'Unsupported media type') from None
    return dependency

def media_representation_decode_text(value,body,rules,*,maximum=1048576):
    media_representation_validate(value,rules);require_utf8(value)
    if not is_text(value) or not isinstance(body,bytes) or type(maximum) is not int or not 0<=maximum<=16777216 or len(body)>maximum:raise ValueError('Invalid text representation')
    return body.decode('utf-8')


def strict_media_parameters(value, *, maximum_parameters=32):
    """Parse an ASCII Content-Type with strict parameter grammar.

    Quoted strings support escaped characters. Duplicate names, trailing
    separators, malformed quotes and bare whitespace are rejected.
    """
    if type(maximum_parameters) is not int or not 0 <= maximum_parameters <= 100:
        raise ValueError("Invalid parameter budget")
    if not isinstance(value, str) or not value.isascii() or len(value) > 1024:
        raise ValueError("Invalid media type")
    if any(ord(c) < 32 and c != "\t" or ord(c) == 127 for c in value):
        raise ValueError("Invalid media character")
    token = re.compile(TOKEN)
    head, sep, tail = value.partition(";")
    kind = head.strip(" \t")
    if not re.fullmatch(TOKEN + "/" + TOKEN, kind) or "*" in kind:
        raise ValueError("Invalid media type")
    parameters = {}
    if not sep:
        return parameters
    pos = 0
    def skip_space(index):
        while index < len(tail) and tail[index] in " \t":
            index += 1
        return index
    while True:
        pos = skip_space(pos)
        name = token.match(tail, pos)
        if name is None:
            raise ValueError("Expected media parameter name")
        key = name.group().lower()
        pos = skip_space(name.end())
        if pos >= len(tail) or tail[pos] != "=":
            raise ValueError("Expected parameter assignment")
        pos = skip_space(pos + 1)
        if pos < len(tail) and tail[pos] == '"':
            pos += 1
            chars = []
            while pos < len(tail):
                char = tail[pos]
                pos += 1
                if char == '"':
                    break
                if char == "\\":
                    if pos == len(tail):
                        raise ValueError("Invalid quoted escape")
                    char = tail[pos]
                    pos += 1
                chars.append(char)
            else:
                raise ValueError("Unterminated quoted parameter")
            parameter = "".join(chars)
        else:
            match = token.match(tail, pos)
            if match is None:
                raise ValueError("Expected media parameter value")
            parameter, pos = match.group(), match.end()
        if key in parameters:
            raise ValueError("Duplicate media parameter")
        if len(parameters) >= maximum_parameters:
            raise ValueError("Parameter budget exceeded")
        parameters[key] = parameter
        pos = skip_space(pos)
        if pos == len(tail):
            return parameters
        if tail[pos] != ";":
            raise ValueError("Expected parameter separator")
        pos += 1
