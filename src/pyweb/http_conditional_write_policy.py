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
