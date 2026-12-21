import hashlib
import json
import re
from starlette.responses import Response
_TAG=re.compile(r'(?:W/)?"[\x21\x23-\x7e\x80-\xff]*"')

def conditional_json(value,if_none_match=None,*,head=False,max_bytes=1048576):
    if type(head) is not bool or type(max_bytes) is not int or not 1<=max_bytes<=67108864:raise ValueError("Invalid response policy")
    raw=json.dumps(value,ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(",",":")).encode()
    if len(raw)>max_bytes:raise ValueError("JSON response exceeds budget")
    tag='W/"'+hashlib.sha256(raw).hexdigest()+'"'
    headers={"ETag":tag,"Cache-Control":"private, no-cache"}
    if if_none_match is not None:
        if not isinstance(if_none_match,str) or len(if_none_match)>8192:raise ValueError("Invalid conditional header")
        remaining=if_none_match.strip(" \t")
        tags=[]
        if remaining=="*":return Response(status_code=304,headers=headers)
        while remaining:
            match=_TAG.match(remaining)
            if not match:raise ValueError("Invalid conditional header")
            tags.append(match.group().removeprefix("W/"))
            if len(tags)>128:raise ValueError("Too many entity tags")
            remaining=remaining[match.end():].lstrip(" \t")
            if not remaining:break
            if not remaining.startswith(",") or not remaining[1:].strip(" \t"):raise ValueError("Invalid conditional header")
            remaining=remaining[1:].lstrip(" \t")
        if not tags:raise ValueError("Invalid conditional header")
        if tag.removeprefix("W/") in tags:return Response(status_code=304,headers=headers)
    if head:headers["Content-Length"]=str(len(raw))
    return Response(content=b"" if head else raw,media_type="application/json",headers=headers)

def canonical_json_bytes(value,*,max_bytes=1048576):
    if type(max_bytes) is not int or not 1<=max_bytes<=67108864: raise ValueError('Invalid byte budget')
    raw=json.dumps(value,ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(',',':')).encode()
    if len(raw)>max_bytes: raise ValueError('Response exceeds budget')
    return raw

def json_etag(value,*,max_bytes=1048576):
    return 'W/"'+hashlib.sha256(canonical_json_bytes(value,max_bytes=max_bytes)).hexdigest()+'"'

def parse_if_none_match(value):
    if value is None: return ()
    if not isinstance(value,str) or len(value)>8192: raise ValueError('Invalid conditional header')
    remaining=value.strip(' \t');tags=[]
    if remaining=='*': return ('*',)
    while remaining:
        match=_TAG.match(remaining)
        if not match: raise ValueError('Invalid entity tag')
        tags.append(match.group())
        if len(tags)>128: raise ValueError('Too many tags')
        remaining=remaining[match.end():].lstrip(' \t')
        if not remaining: break
        if not remaining.startswith(',') or not remaining[1:].strip(' \t'): raise ValueError('Invalid tag list')
        remaining=remaining[1:].lstrip(' \t')
    if not tags: raise ValueError('Empty tag list')
    return tuple(tags)

def weak_tag_match(left,right):
    if not isinstance(left,str) or not isinstance(right,str) or not _TAG.fullmatch(left) or not _TAG.fullmatch(right): raise ValueError('Invalid entity tag')
    return left.removeprefix('W/')==right.removeprefix('W/')

def if_none_match_matches(header,tag):
    if not isinstance(tag,str) or not _TAG.fullmatch(tag): raise ValueError('Invalid entity tag')
    rows=parse_if_none_match(header)
    return rows==('*',) or any(weak_tag_match(v,tag) for v in rows)

def conditional_json_plan(value,header=None,*,method='GET',max_bytes=1048576):
    if method not in ('GET','HEAD'): raise ValueError('Unsupported conditional method')
    raw=canonical_json_bytes(value,max_bytes=max_bytes);tag='W/"'+hashlib.sha256(raw).hexdigest()+'"';matched=if_none_match_matches(header,tag)
    return {'status':304 if matched else 200,'etag':tag,'length':len(raw),'body':b'' if matched or method=='HEAD' else raw}

def conditional_json_headers(value,header=None,*,method='GET',max_bytes=1048576):
    plan=conditional_json_plan(value,header,method=method,max_bytes=max_bytes)
    headers={'ETag':plan['etag'],'Cache-Control':'private, no-cache'}
    if plan['status']==200: headers['Content-Length']=str(plan['length'])
    return headers

def conditional_json_response(value,header=None,*,method='GET',max_bytes=1048576):
    plan=conditional_json_plan(value,header,method=method,max_bytes=max_bytes)
    headers={'ETag':plan['etag'],'Cache-Control':'private, no-cache'}
    if plan['status']==200: headers['Content-Length']=str(plan['length'])
    return Response(plan['body'],status_code=plan['status'],media_type='application/json' if plan['status']==200 else None,headers=headers)

def conditional_header_inventory(values):
    from itertools import islice
    if isinstance(values,(str,bytes)): raise ValueError('Expected headers')
    rows=tuple(islice(values,33))
    if len(rows)>32 or any(not isinstance(v,str) for v in rows): raise ValueError('Invalid headers')
    value=','.join(rows) if rows else None;parse_if_none_match(value)
    return value

def conditional_json_request(request,value,*,max_bytes=1048576):
    from fastapi import HTTPException
    try: header=conditional_header_inventory(request.headers.getlist('if-none-match'))
    except ValueError: raise HTTPException(400,'Invalid conditional header') from None
    return conditional_json_response(value,header,method=request.method,max_bytes=max_bytes)
