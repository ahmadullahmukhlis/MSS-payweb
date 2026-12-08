import hashlib
import json
from starlette.responses import Response

def conditional_json(value,if_none_match=None,*,head=False):
    raw=json.dumps(value,ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(",",":")).encode()
    tag='W/"'+hashlib.sha256(raw).hexdigest()+'"'
    headers={"ETag":tag,"Cache-Control":"private, no-cache"}
    if if_none_match is not None:
        if not isinstance(if_none_match,str) or len(if_none_match)>8192:raise ValueError("Invalid conditional header")
        tags=[t.strip().removeprefix("W/") for t in if_none_match.split(",")]
        if if_none_match.strip()=="*" or tag.removeprefix("W/") in tags:
            return Response(status_code=304,headers=headers)
    if head:
        headers["Content-Length"]=str(len(raw))
    return Response(content=b"" if head else raw,media_type="application/json",headers=headers)
