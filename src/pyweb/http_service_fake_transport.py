from collections import defaultdict,deque
import httpx
from .http_client import ServiceHttp

class HttpFake:
    def __init__(self,base_url):
        self.routes=defaultdict(deque)
        self.requests=[]
        self.client=httpx.Client(transport=httpx.MockTransport(lambda request:fake_handle_fixture(self,request)),follow_redirects=False)
        self.service=ServiceHttp(base_url,client=self.client)
    def respond(self,method,path,status=200,*,json=None):
        if type(status) is not int or not 100<=status<=599:raise ValueError('Invalid status')
        self.routes[fake_route_key(self,method,path)].append((status,json))
    def _handle(self,request):
        self.requests.append(request)
        key=(request.method,str(request.url))
        if not self.routes.get(key):raise AssertionError("Unexpected HTTP request")
        status,body=self.routes[key].popleft()
        if status is None:raise body
        return httpx.Response(status,json=body) if body is not None else httpx.Response(status)
    def assert_consumed(self):
        if not (not any(self.routes.values())): raise AssertionError("Unused HTTP responses")
    def close(self):self.client.close()
    def __enter__(self):return self
    def __exit__(self,*exc):self.close()

    def respond_raw(self,method,path,*,status=200,content=b'',headers=None):
        return fake_respond_raw(self,method,path,status=status,content=content,headers=headers)

    def respond_error(self,method,path,exception):
        if not isinstance(exception,httpx.TransportError):
            raise TypeError("Expected HTTP transport error")
        self.routes[fake_route_key(self,method,path)].append((None,exception))

    def request_count(self,method=None,path=None):
        return len(self.matching_requests(method,path))

    def matching_requests(self,method=None,path=None):
        return tuple(req for req in self.requests if (method is None or req.method==method.upper()) and (path is None or req.url.path==path))

    def assert_requested(self,method,path,count=1):
        if self.request_count(method,path)!=count:raise AssertionError("Unexpected HTTP request count")

    def assert_not_requested(self,method,path):
        self.assert_requested(method,path,0)

    def last_request(self,method=None,path=None):
        requests=self.matching_requests(method,path)
        if not requests:raise AssertionError("No matching HTTP request")
        return requests[-1]

    def assert_header(self,method,path,name,value):
        if self.last_request(method,path).headers.get(name)!=value:raise AssertionError("Unexpected request header")

    def assert_json(self,method,path,expected):
        import json
        if json.loads(self.last_request(method,path).content)!=expected:raise AssertionError("Unexpected JSON body")

    def assert_sequence(self,*expected):
        actual=tuple((r.method,r.url.path) for r in self.requests)
        if actual!=expected:raise AssertionError("Unexpected request sequence")

    def respond_sequence(self,method,path,responses):
        if not isinstance(responses,(list,tuple)) or not 1<=len(responses)<=100:raise ValueError("Invalid response sequence")
        for status,body in responses:
            if type(status) is not int or not 100<=status<=599:raise ValueError("Invalid status")
        for status,body in responses:self.respond(method,path,status,json=body)

    def clear_requests(self):
        self.requests.clear()

    def pending_count(self):
        return sum(len(rows) for rows in self.routes.values())

    def pending_routes(self):
        return tuple((method,url,len(rows)) for (method,url),rows in self.routes.items() if rows)

    def assert_nothing_sent(self):
        if self.requests: raise AssertionError('Unexpected requests')

    def assert_total(self,count):
        if type(count) is not int or count<0: raise ValueError('Invalid count')
        if len(self.requests)!=count: raise AssertionError('Unexpected total requests')

    def first_request(self,method=None,path=None):
        rows=self.matching_requests(method,path)
        if not rows: raise AssertionError('No matching request')
        return rows[0]

    def assert_query(self,method,path,expected):
        if tuple(self.last_request(method,path).url.params.multi_items())!=tuple(expected): raise AssertionError('Unexpected query')

    def assert_body(self,method,path,expected):
        if self.last_request(method,path).content!=expected: raise AssertionError('Unexpected body')

    def assert_header_missing(self,method,path,name):
        if name in self.last_request(method,path).headers: raise AssertionError('Unexpected header')

    def assert_only_paths(self,*paths):
        if set(r.url.path for r in self.requests)-set(paths): raise AssertionError('Unexpected request paths')

    def clear_responses(self):
        count=self.pending_count()
        self.routes.clear()
        getattr(self,'_raw_fixtures',{}).clear()
        return count

def fake_route_key(fake,method,path):
    if not isinstance(method,str) or not method.isalpha() or not isinstance(path,str) or not path.startswith('/') or path.startswith('//'): raise ValueError('Invalid fixture route')
    return method.upper(),str(httpx.URL(fake.service.base+path))

def fake_respond_raw(fake,method,path,*,status=200,content=b'',headers=None):
    if type(status) is not int or not 100<=status<=599 or not isinstance(content,bytes): raise ValueError('Invalid fixture')
    key=fake_route_key(fake,method,path)
    headers=httpx.Headers(headers or {})
    fake.routes[key].append((status,None))
    queue=getattr(fake,'_raw_fixtures',None)
    if queue is None: queue={};fake._raw_fixtures=queue
    queue.setdefault(key,{})[len(fake.routes[key])-1]=(content,headers or {})
    return key

def fake_handle_fixture(fake,request):
    key=(request.method,str(request.url));raw=getattr(fake,'_raw_fixtures',{}).get(key,{})
    if not fake.routes.get(key):
        return fake._handle(request)
    # Advance raw fixture positions even when a queued transport error raises.
    if raw:
        fake._raw_fixtures[key]={i-1:v for i,v in raw.items() if i>0}
    if 0 not in raw:
        return fake._handle(request)
    fake.requests.append(request)
    status,_=fake.routes[key].popleft()
    content,headers=raw[0]
    return httpx.Response(status,content=content,headers=headers)

def fake_fixture_transport(fake):
    return httpx.MockTransport(lambda request:fake_handle_fixture(fake,request))

def fake_request_urls(fake):
    return tuple(str(r.url) for r in fake.requests)

def fake_request_methods(fake):
    return tuple(r.method for r in fake.requests)

def fake_assert_no_query(fake,method,path):
    if not (not fake.last_request(method,path).url.query): raise AssertionError('Unexpected query string')

def fake_assert_request_origin(fake,origin):
    from .http_client_origin_policy import OriginPolicy
    policy=OriginPolicy([origin])
    if not (all(policy.permits(str(r.url)) for r in fake.requests)): raise AssertionError('Unexpected origin')

def fake_fixture_summary(fake):
    return {'sent':len(fake.requests),'pending':fake.pending_count(),'routes':fake.pending_routes()}

def fake_reset_fixtures(fake):
    count=fake.clear_responses();fake.clear_requests();getattr(fake,'_raw_fixtures',{}).clear()
    return count
