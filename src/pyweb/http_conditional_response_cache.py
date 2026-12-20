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
