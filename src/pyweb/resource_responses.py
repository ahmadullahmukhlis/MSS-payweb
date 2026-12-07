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
