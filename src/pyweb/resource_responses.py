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

    def item_response(self,value,*,status=200,headers=None):
        return self.response(self.item(value),status,headers)

    def one_response(self,value,*,status=200,headers=None):
        return self.response(self.one(value),status,headers)

    def collection_response(self,values,*,status=200,headers=None):
        return self.response(self.collection(values),status,headers)

    def paginated_response(self,query,*,page=1,per_page=20,headers=None):
        return self.response(self.paginated(query,page=page,per_page=per_page),headers=headers)

    def one_if_present(self,value):
        if value is None: return self.problem(404,'Not found')
        return self.one_response(value)

    def collection_with_count(self,values):
        payload=self.collection(values)
        return self.response(self.with_meta(payload,{'count':len(payload['data'])}))

    def validation_problem(self,errors,*,status=422):
        if not isinstance(errors,dict) or not errors or any(not isinstance(k,str) or not isinstance(v,(list,tuple)) or not v or any(not isinstance(m,str) for m in v) for k,v in errors.items()) or status not in (400,422): raise ValueError('Invalid validation errors')
        return JSONResponse({'type':'about:blank','title':'Validation failed','status':status,'errors':errors},status_code=status,media_type='application/problem+json')

    def private_payload(self,payload,*,status=200):
        return self.response(payload,status,{'Cache-Control':'private, no-store'})

    def with_etag(self,payload,*,weak=False):
        from .http_conditional import weak_etag,strong_etag
        if type(weak) is not bool: raise ValueError('Invalid weak flag')
        result=self.response(payload)
        result.headers['ETag']=(weak_etag if weak else strong_etag)(result.body)
        return result

    def conditional_payload(self,payload,method,headers):
        from .http_conditional import conditional_status
        from starlette.responses import Response
        result=self.with_etag(payload)
        status=conditional_status(method,headers,result.headers['etag'])
        if status==304: return Response(status_code=304,headers={'ETag':result.headers['etag']})
        if status==412: return self.problem(412,'Precondition failed')
        if method.upper()=='HEAD': return Response(status_code=200,headers=dict(result.headers))
        return result

    def bounded_collection_response(self,values,*,limit=100,status=200,headers=None):
        return self.response(self.resource.bounded_collection(values,limit=limit),status,headers)

    def one_or_null_response(self,value,*,status=200,headers=None):
        return self.response(self.resource.one_or_null(value),status,headers)

    def keyed_collection_response(self,values,*,status=200,headers=None):
        return self.response(self.resource.keyed_collection(values),status,headers)

    def sparse_item_response(self,value,fields,*,status=200,headers=None):
        return self.response(self.resource.sparse_item(value,fields),status,headers)

    def sparse_collection_response(self,values,fields,*,status=200,headers=None):
        return self.response(self.resource.sparse_collection(values,fields),status,headers)

    def collection_with_meta_response(self,values,meta,*,status=200,headers=None):
        return self.response(self.resource.collection_with_meta(values,meta=meta),status,headers)

    def one_with_meta_response(self,value,meta,*,status=200,headers=None):
        return self.response(self.resource.one_with_meta(value,meta=meta),status,headers)

    def from_page_response(self,result,*,headers=None):
        return self.response(self.resource.from_page(result),headers=headers)

    def from_simple_page_response(self,result,*,headers=None):
        return self.response(self.resource.from_simple_page(result),headers=headers)

    def ndjson_response(self,values):
        from starlette.responses import StreamingResponse
        return StreamingResponse(self.resource.ndjson(values),media_type='application/x-ndjson',headers={'Cache-Control':'no-store'})

    def bad_request(self,detail=None):
        return self.problem(400,'Bad request',detail)

    def unauthorized(self,detail=None):
        response=self.problem(401,'Unauthorized',detail)
        response.headers['Cache-Control']='no-store'
        return response

    def forbidden(self,detail=None):
        response=self.problem(403,'Forbidden',detail)
        response.headers['Cache-Control']='no-store'
        return response

    def not_found(self,detail=None):
        return self.problem(404,'Not found',detail)

    def conflict(self,detail=None):
        return self.problem(409,'Conflict',detail)

    def gone(self,detail=None):
        return self.problem(410,'Gone',detail)

    def unprocessable(self,detail=None):
        return self.problem(422,'Unprocessable content',detail)

    def service_unavailable(self,seconds=None):
        if seconds is not None: return self.retry_later(seconds,status=503)
        return self.problem(503,'Service unavailable')

    def too_many_requests(self,seconds):
        return self.retry_later(seconds,status=429)

    def reset_content(self,headers=None):
        from starlette.responses import Response
        return Response(status_code=205,headers=headers)

    def bounded_payload(self,payload,*,maximum_bytes=1048576,status=200):
        if type(maximum_bytes) is not int or not 1<=maximum_bytes<=16777216: raise ValueError("Invalid byte budget")
        response=self.response(payload,status)
        if len(response.body)>maximum_bytes: raise ValueError("Response exceeds byte budget")
        return response

    def cursor_page_response(self,result):
        return self.response(self.resource.from_cursor_page(result))

    def localized_payload(self,payload,language):
        import re
        if not isinstance(language,str) or not re.fullmatch(r"[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*",language): raise ValueError("Invalid language")
        return self.response(payload,headers={"Content-Language":language,"Vary":"Accept-Language"})

    def downloadable_payload(self,payload,filename):
        import re
        if not isinstance(filename,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,100}\.json",filename): raise ValueError("Invalid filename")
        return self.response(payload,headers={"Content-Disposition":f'attachment; filename="{filename}"',"Cache-Control":"no-store"})

    def head_payload(self,payload):
        from starlette.responses import Response
        original=self.response(payload)
        return Response(headers=dict(original.headers))

    def private_problem(self,status,title,detail=None):
        response=self.problem(status,title,detail)
        response.headers["Cache-Control"]="private, no-store"
        return response

    def created_local(self,value,location):
        from .url_components import relative_target
        return self.created(value,relative_target(location))

    def empty_collection_response(self,*,total=0):
        if type(total) is not int or total<0: raise ValueError("Invalid total")
        return self.response({"data":[],"meta":{"count":0,"total":total}})

    def private_conditional_payload(self,payload,method,headers):
        result=self.conditional_payload(payload,method,headers)
        result.headers["Cache-Control"]="private, no-store"
        return result

    def content_location_payload(self,payload,location):
        from .url_components import relative_target
        return self.response(payload,headers={"Content-Location":relative_target(location)})