from fastapi.responses import JSONResponse
from .resources import Resource
def _status(code):
    if type(code) is not int or not 200<=code<=599 or code in (204,205,304):raise ValueError('Invalid JSON response status')
    return code
class ResourceResponse:
    def __init__(self,resource):
        if not isinstance(resource,type) or not issubclass(resource,Resource):raise TypeError('Resource subclass required')
        self.resource=resource
    def item(self,value):return self.resource.item(value)
    def one(self,value):return self.resource.one(value)
    def collection(self,values):return self.resource.collection(values)
    def paginated(self,query,**options):return self.resource.paginated(query,**options)
    def with_meta(self,payload,meta):
        if not isinstance(meta,dict):raise TypeError('Expected mapping')
        return {**payload,'meta':{**payload.get('meta',{}),**meta}}
    def with_links(self,payload,links):
        if not isinstance(links,dict) or any(not isinstance(v,(str,type(None))) for v in links.values()):raise ValueError('Invalid links')
        return {**payload,'links':dict(links)}
    def envelope(self,payload,key='data'):
        if not isinstance(key,str) or not key or key in ('meta','links'):raise ValueError('Invalid wrapper')
        return {key:payload}
    def response(self,payload,status=200,headers=None):return JSONResponse(payload,status_code=_status(status),headers=headers)
    def created(self,value,location=None):
        return self.response(self.one(value),201,{'Location':location} if location else None)
    def accepted(self,value):return self.response(self.one(value),202)
    def private(self,value):return self.response(self.one(value),headers={'Cache-Control':'private, no-store'})
    def empty(self):
        from starlette.responses import Response
        return Response(status_code=204)

    def problem(self,status,title,detail=None):
        if type(status) is not int or not 400<=status<=599:raise ValueError("Expected error status")
        payload={"type":"about:blank","title":title,"status":status}
        if detail is not None:payload["detail"]=detail
        return JSONResponse(payload,status_code=status,media_type="application/problem+json")

    def with_warning(self,payload,warning):
        if not isinstance(warning,str) or not warning.strip():raise ValueError("Invalid warning")
        meta=payload.get("meta",{})
        return self.with_meta(payload,{"warnings":[*meta.get("warnings",[]),warning]})

    def with_request_id(self,payload,request_id):
        import re
        if not isinstance(request_id,str) or not re.fullmatch(r"[a-f0-9]{32}",request_id):raise ValueError("Invalid request ID")
        return self.with_meta(payload,{"request_id":request_id})

    def with_total(self,payload,total):
        if type(total) is not int or total<0:raise ValueError("Invalid total")
        return self.with_meta(payload,{"total":total})

    def with_version(self,payload,version):
        if not isinstance(version,str) or not 1<=len(version)<=64:raise ValueError("Invalid version")
        return self.with_meta(payload,{"version":version})

    def no_content(self,headers=None):
        from starlette.responses import Response
        return Response(status_code=204,headers=headers)

    def not_modified(self,etag):
        from starlette.responses import Response
        from .http_conditional import parse_etags
        if parse_etags(etag)!=(etag,) or etag=="*":raise ValueError("Expected entity tag")
        return Response(status_code=304,headers={"ETag":etag})

    def retry_later(self,seconds,*,status=503):
        if type(seconds) is not int or not 0<=seconds<=86400 or status not in (429,503):raise ValueError("Invalid retry response")
        return self.response({"message":"Retry later"},status,{"Retry-After":str(seconds)})

    def cached_payload(self,payload,seconds,*,public=False):
        from .http_cache_policy import public_cache,private_cache
        if type(public) is not bool:raise ValueError("Invalid cache visibility")
        return self.response(payload,headers={"Cache-Control":(public_cache if public else private_cache)(seconds)})

    def vary_payload(self,payload,*headers):
        from .http_cache_policy import vary_header
        return self.response(payload,headers={"Vary":vary_header(*headers)})
