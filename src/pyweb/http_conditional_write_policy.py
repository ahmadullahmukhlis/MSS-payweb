from fastapi import HTTPException
import re
_TAG=re.compile(r'(?:W/)?"[\x21\x23-\x7e\x80-\xff]*"')
def require_if_match(header,current,*,allow_wildcard=True):
    if not isinstance(current,str) or not _TAG.fullmatch(current) or current.startswith("W/") or type(allow_wildcard) is not bool:raise ValueError("Expected strong ETag")
    if header is None:raise HTTPException(428,"If-Match required")
    if not isinstance(header,str) or len(header)>8192:raise HTTPException(400,"Invalid If-Match")
    value=header.strip(" \t")
    if value=="*":
        if allow_wildcard:return
        raise HTTPException(412,"Resource version required")
    tags=[]
    while value:
        match=_TAG.match(value)
        if not match:raise HTTPException(400,"Invalid If-Match")
        tags.append(match.group())
        if len(tags)>128:raise HTTPException(400,"Invalid If-Match")
        value=value[match.end():].lstrip(" \t")
        if not value:break
        if not value.startswith(",") or not value[1:].strip(" \t"):raise HTTPException(400,"Invalid If-Match")
        value=value[1:].lstrip(" \t")
    if not tags:raise HTTPException(400,"Invalid If-Match")
    if current not in tags:raise HTTPException(412,"Resource version changed")

def validate_strong_etag(value):
    if not isinstance(value,str) or not 2<=len(value)<=8192 or value[0]!='"' or value[-1]!='"' or any(not (ord(c)==33 or 35<=ord(c)<=126 or 128<=ord(c)<=255) for c in value[1:-1]):raise ValueError("Expected strong ETag")
    return value

def parse_if_match(header):
    import re
    if not isinstance(header,str) or not 1<=len(header)<=8192:raise ValueError("Invalid If-Match")
    value=header.strip(" \t")
    if value=="*":return "*"
    pattern=re.compile(r'(?:W/)?"[\x21\x23-\x7e\x80-\xff]*"')
    tags=[];index=0
    while index<len(value):
        match=pattern.match(value,index)
        if not match:raise ValueError("Invalid If-Match")
        tags.append(match.group());index=match.end()
        while index<len(value) and value[index] in " \t":index+=1
        if index==len(value):return tuple(tags)
        if value[index]!=",":raise ValueError("Invalid If-Match")
        index+=1
        while index<len(value) and value[index] in " \t":index+=1
    raise ValueError("Invalid If-Match")

def strong_match(left,right):
    return validate_strong_etag(left)==validate_strong_etag(right)

def if_match_satisfied(header,current):
    if current is not None:validate_strong_etag(current)
    parsed=parse_if_match(header)
    return current is not None and (parsed=="*" or current in parsed)

def precondition_status(header,current):
    if current is not None:validate_strong_etag(current)
    if header is None:return 428
    try:matched=if_match_satisfied(header,current)
    except ValueError:return 400
    return None if matched else 412

def require_strict_if_match(header,current):
    status=precondition_status(header,current)
    if status is not None:raise HTTPException(status,{428:"If-Match required",400:"Invalid If-Match",412:"Resource version changed"}[status])
    return current

def if_none_match_satisfied(header,current):
    if current is not None:validate_strong_etag(current)
    parsed=parse_if_match(header)
    if current is None:return True
    if parsed=="*":return False
    return all((tag[2:] if tag.startswith("W/") else tag)!=current for tag in parsed)

def require_if_none_match(header,current):
    if current is not None:validate_strong_etag(current)
    if header is None:raise HTTPException(428,"If-None-Match required")
    try:matched=if_none_match_satisfied(header,current)
    except ValueError:raise HTTPException(400,"Invalid If-None-Match") from None
    if not matched:raise HTTPException(412,"Resource version changed")
    return True

def etag_for_bytes(data):
    import hashlib
    if not isinstance(data,bytes):raise TypeError("Expected bytes")
    return '"'+hashlib.sha256(data).hexdigest()+'"'

def conditional_write_report(header,current):
    status=precondition_status(header,current)
    return {"allowed":status is None,"status":status,"exists":current is not None}


def parse_bounded_etags(header,*,max_tags=128):
    if type(max_tags) is not int or not 1<=max_tags<=128:raise ValueError('Invalid tag budget')
    parsed=parse_if_match(header)
    if parsed!='*' and len(parsed)>max_tags:raise ValueError('Too many tags')
    return parsed


def strong_tag_candidates(header,**limits):
    tags=parse_bounded_etags(header,**limits)
    return tags if tags=='*' else tuple(v for v in tags if not v.startswith('W/'))


def weak_tag_candidates(header,**limits):
    tags=parse_bounded_etags(header,**limits)
    return tags if tags=='*' else tuple(v[2:] if v.startswith('W/') else v for v in tags)


def conditional_create_status(header,current):
    if current is not None:validate_strong_etag(current)
    if header is None:return 428
    try:tags=parse_bounded_etags(header)
    except ValueError:return 400
    if tags!='*':return 400
    return None if current is None else 412


def require_conditional_create(header,current):
    status=conditional_create_status(header,current)
    if status is not None:raise HTTPException(status,'Conditional create denied')
    return True


def conditional_update_status(header,current,*,allow_wildcard=False):
    if type(allow_wildcard) is not bool:raise ValueError('Invalid wildcard policy')
    if current is not None:validate_strong_etag(current)
    if header is None:return 428
    try:tags=parse_bounded_etags(header)
    except ValueError:return 400
    if tags=='*':return None if allow_wildcard and current is not None else 412
    return None if current is not None and current in tags else 412


def require_conditional_update(header,current,**options):
    status=conditional_update_status(header,current,**options)
    if status is not None:raise HTTPException(status,'Conditional update denied')
    return current


def conditional_delete_status(header,current,**options):
    return conditional_update_status(header,current,**options)


def etag_response_headers(data):
    return {'ETag':etag_for_bytes(data)}


def conditional_operation_report(operation,header,current):
    if operation=='create':status=conditional_create_status(header,current)
    elif operation in ('update','delete'):status=conditional_update_status(header,current)
    else:raise ValueError('Invalid operation')
    return {'operation':operation,'allowed':status is None,'status':status}
