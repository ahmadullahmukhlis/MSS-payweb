from collections import defaultdict,deque
import httpx
from .http_client import ServiceHttp

class HttpFake:
    def __init__(self,base_url):
        self.routes=defaultdict(deque)
        self.requests=[]
        self.client=httpx.Client(transport=httpx.MockTransport(self._handle),follow_redirects=False)
        self.service=ServiceHttp(base_url,client=self.client)
    def respond(self,method,path,status=200,*,json=None):
        self.routes[(method.upper(),self.service.base+path)].append((status,json))
    def _handle(self,request):
        self.requests.append(request)
        key=(request.method,str(request.url))
        if not self.routes.get(key):raise AssertionError("Unexpected HTTP request")
        status,body=self.routes[key].popleft()
        return httpx.Response(status,json=body) if body is not None else httpx.Response(status)
    def assert_consumed(self):
        assert not any(self.routes.values()),"Unused HTTP responses"
    def close(self):self.client.close()
    def __enter__(self):return self
    def __exit__(self,*exc):self.close()
