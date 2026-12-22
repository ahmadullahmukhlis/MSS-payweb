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

def conditional_version_inventory(versions):
    if not isinstance(versions,dict) or len(versions)>1000 or any(not isinstance(k,str) or not k for k in versions):raise ValueError('Invalid versions')
    return {k:validate_strong_etag(v) if v is not None else None for k,v in versions.items()}

def conditional_write_batch(operations,versions):
    versions=conditional_version_inventory(versions)
    if not isinstance(operations,(list,tuple)) or len(operations)>1000:raise ValueError('Invalid operations')
    rows=[];seen=set()
    for op in operations:
        if not isinstance(op,dict) or set(op)!={'resource','operation','header'} or op['resource'] not in versions or op['resource'] in seen:raise ValueError('Invalid operation')
        key=op['resource'];seen.add(key);rows.append({'resource':key,**conditional_operation_report(op['operation'],op['header'],versions[key])})
    return tuple(rows)

def conditional_write_require_batch(operations,versions):
    rows=conditional_write_batch(operations,versions)
    for v in rows:
        if not v['allowed']:raise HTTPException(v['status'],'Conditional batch denied')
    return rows

def conditional_write_batch_report(operations,versions):
    rows=conditional_write_batch(operations,versions)
    return {'ready':all(v['allowed'] for v in rows),'denied':tuple(v['resource'] for v in rows if not v['allowed']),'count':len(rows)}

def conditional_version_changes(before,after):
    a,b=map(conditional_version_inventory,(before,after))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def conditional_version_digest(versions):
    import hashlib,json
    return hashlib.sha256(json.dumps(conditional_version_inventory(versions),sort_keys=True).encode()).hexdigest()

def conditional_version_verify(versions,digest):
    import hmac
    if not isinstance(digest,str) or not hmac.compare_digest(conditional_version_digest(versions),digest):raise ValueError('Version inventory mismatch')
    return conditional_version_inventory(versions)

def conditional_version_checkpoint(versions):
    return {'versions':conditional_version_inventory(versions),'digest':conditional_version_digest(versions)}

def conditional_version_restore(document):
    if not isinstance(document,dict) or set(document)!={'versions','digest'}:raise ValueError('Invalid checkpoint')
    return conditional_version_verify(document['versions'],document['digest'])

def conditional_write_checkpoint_gate(operations,versions,checkpoint):
    expected=conditional_version_restore(checkpoint);actual=conditional_version_inventory(versions)
    if expected!=actual:raise HTTPException(412,'Resource inventory changed')
    return conditional_write_require_batch(operations,actual)


def conditional_header_value(headers,name):
    values=headers.getlist(name)
    if len(values)>1:raise HTTPException(400,"Ambiguous precondition")
    return values[0] if values else None

def conditional_write_admission(operation,headers,current):
    if operation not in ("create","update","delete"):raise ValueError("Invalid operation")
    header=conditional_header_value(headers,"if-none-match" if operation=="create" else "if-match")
    if operation=="create":require_conditional_create(header,current)
    else:require_conditional_update(header,current)
    return current

def conditional_write_apply(operation,headers,load,mutate):
    from .orm_tools import sync_call
    current=sync_call(load)
    conditional_write_admission(operation,headers,current)
    result=sync_call(mutate,current)
    if not isinstance(result,dict) or result.get("applied") is not True:raise HTTPException(412,"Resource version changed")
    return result

def conditional_write_transaction(db,operation,headers,load,mutate):
    from .orm_tools import sync_call
    with db.transaction() as session:
        return conditional_write_apply(operation,headers,lambda:sync_call(load,session),lambda current:sync_call(mutate,session,current))

def conditional_write_authorized(operation,headers,load,mutate,*,actor,authorize):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor,operation) is not True:raise HTTPException(403,"Mutation denied")
    return conditional_write_apply(operation,headers,load,mutate)

def conditional_write_result(result):
    if not isinstance(result,dict) or result.get("applied") is not True:raise ValueError("Invalid result")
    tag=result.get("etag")
    return {"Cache-Control":"no-store",**({"ETag":validate_strong_etag(tag)} if tag is not None else {})}

def conditional_write_response(result,*,status=200):
    from starlette.responses import Response,JSONResponse
    headers=conditional_write_result(result)
    if status==204:return Response(status_code=204,headers=headers)
    if status not in (200,201,202):raise ValueError("Invalid status")
    return JSONResponse(result.get("body"),status_code=status,headers=headers)

def conditional_write_service(operation,load,mutate):
    if operation not in ("create","update","delete") or not callable(load) or not callable(mutate):raise ValueError("Invalid mutation service")
    return lambda headers:conditional_write_apply(operation,headers,load,mutate)

def conditional_write_dependency(operation,load):
    from fastapi import Request
    from .orm_tools import sync_call
    if operation not in ("create","update","delete") or not callable(load):raise ValueError("Invalid dependency")
    def dependency(request:Request):return conditional_write_admission(operation,request.headers,sync_call(load,request))
    return dependency

def conditional_write_error(status):
    from starlette.responses import JSONResponse
    if status not in (400,403,412,428):raise ValueError("Invalid error")
    return JSONResponse({"message":"Conditional mutation rejected"},status_code=status,headers={"Cache-Control":"no-store"})
