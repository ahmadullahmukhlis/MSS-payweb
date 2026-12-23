"""Laravel-style fluent assertions around an HTTPX test response."""
from .json_serialization import strict_loads, pointer_get, json_equal

class TestResponse:
    __test__=False

    def __init__(self,response):
        import httpx
        if not isinstance(response,httpx.Response): raise TypeError('Expected HTTPX response')
        self.response=response

    def assert_status(self,status):
        if type(status) is not int or not 100<=status<=599: raise ValueError('Invalid status')
        if self.response.status_code!=status: raise AssertionError('Unexpected HTTP status')
        return self

    def assert_successful(self):
        if not 200<=self.response.status_code<300: raise AssertionError('Expected successful response')
        return self

    def assert_redirect(self,location=None):
        if self.response.status_code not in (301,302,303,307,308): raise AssertionError('Expected redirect')
        if location is not None and self.response.headers.get('location')!=location: raise AssertionError('Unexpected redirect destination')
        return self

    def assert_header(self,name,value=None):
        values=self.response.headers.get_list(name)
        if not values or value is not None and value not in values: raise AssertionError('Header assertion failed')
        return self

    def assert_header_missing(self,name):
        if name in self.response.headers: raise AssertionError('Unexpected response header')
        return self

    def _json(self):
        media=self.response.headers.get('content-type','').split(';',1)[0].strip().lower()
        if media!='application/json' and not media.endswith('+json'): raise AssertionError('Expected JSON response')
        try: return strict_loads(self.response.content)
        except (ValueError,RecursionError) as exc: raise AssertionError('Invalid JSON response') from exc

    def assert_json(self,expected):
        if not json_equal(self._json(),expected): raise AssertionError('Unexpected JSON document')
        return self

    def assert_json_path(self,path,expected):
        try: actual=pointer_get(self._json(),path)
        except KeyError: raise AssertionError('Missing JSON path') from None
        if not json_equal(actual,expected): raise AssertionError('Unexpected JSON path value')
        return self

    def assert_json_missing_path(self,path):
        try: pointer_get(self._json(),path)
        except KeyError: return self
        raise AssertionError('Unexpected JSON path')

    def assert_json_count(self,count,path=''):
        if type(count) is not int or count<0: raise ValueError('Invalid count')
        value=pointer_get(self._json(),path)
        if not isinstance(value,(list,dict)) or len(value)!=count: raise AssertionError('Unexpected JSON collection size')
        return self

    def assert_no_content(self,status=204):
        self.assert_status(status)
        if self.response.content: raise AssertionError('Expected empty response')
        return self

    def assert_status_in(self,*statuses):
        if not statuses or any(type(s) is not int or not 100<=s<=599 for s in statuses): raise ValueError('Invalid status selection')
        if self.response.status_code not in statuses: raise AssertionError('Unexpected status')
        return self

    def assert_client_error(self):
        if not 400<=self.response.status_code<500: raise AssertionError('Expected client error')
        return self

    def assert_server_error(self):
        if not 500<=self.response.status_code<600: raise AssertionError('Expected server error')
        return self

    def assert_see(self,text):
        if text not in self.response.text: raise AssertionError('Missing response text')
        return self

    def assert_dont_see(self,text):
        if text in self.response.text: raise AssertionError('Unexpected response text')
        return self

    def assert_json_keys(self,*keys,path=''):
        value=pointer_get(self._json(),path)
        if not isinstance(value,dict) or not set(keys)<=value.keys(): raise AssertionError('Missing JSON keys')
        return self

    def assert_exact_json_keys(self,*keys,path=''):
        value=pointer_get(self._json(),path)
        if not isinstance(value,dict) or set(keys)!=value.keys(): raise AssertionError('Unexpected JSON keys')
        return self

    def assert_json_contains(self,path,expected):
        value=pointer_get(self._json(),path)
        if not isinstance(value,list) or not any(json_equal(v,expected) for v in value): raise AssertionError('Missing JSON item')
        return self

    def assert_content_type(self,media):
        actual=self.response.headers.get('content-type','').split(';',1)[0].strip().lower()
        if actual!=media.lower(): raise AssertionError('Unexpected media type')
        return self

    def assert_no_store(self):
        directives={v.strip().lower() for v in self.response.headers.get('cache-control','').split(',')}
        if 'no-store' not in directives or 'public' in directives: raise AssertionError('Expected non-storable response')
        return self

    def assert_ok(self):
        return self.assert_status(200)

    def assert_created(self):
        return self.assert_status(201)

    def assert_unauthorized(self):
        return self.assert_status(401)

    def assert_forbidden(self):
        return self.assert_status(403)

    def assert_not_found(self):
        return self.assert_status(404)

    def assert_unprocessable(self):
        return self.assert_status(422)

    def assert_too_many_requests(self):
        return self.assert_status(429)

    def assert_header_values(self,name,expected):
        if not isinstance(expected,(list,tuple)) or any(not isinstance(v,str) for v in expected): raise ValueError('Expected header values')
        if self.response.headers.get_list(name)!=list(expected): raise AssertionError('Unexpected header values')
        return self

    def assert_json_missing_item(self,path,unexpected):
        try: value=pointer_get(self._json(),path)
        except KeyError: raise AssertionError('Missing JSON path') from None
        if not isinstance(value,list) or any(json_equal(v,unexpected) for v in value): raise AssertionError('Unexpected JSON item or type')
        return self

    def assert_body_length(self,length):
        if type(length) is not int or length<0: raise ValueError('Invalid body length')
        if len(self.response.content)!=length: raise AssertionError('Unexpected body length')
        return self

    def assert_json_type(self,path,kind):
        if not isinstance(kind,type): raise TypeError("Expected type")
        if type(pointer_get(self._json(),path)) is not kind: raise AssertionError("Unexpected JSON type")
        return self

    def assert_json_subset(self,expected,path=""):
        if not isinstance(expected,dict): raise TypeError("Expected object")
        actual=pointer_get(self._json(),path)
        if not isinstance(actual,dict) or any(k not in actual or not json_equal(actual[k],v) for k,v in expected.items()):
            raise AssertionError("JSON subset differs")
        return self

    def assert_json_null(self,path):
        return self.assert_json_path(path,None)

    def assert_json_nonnull(self,path):
        if pointer_get(self._json(),path) is None: raise AssertionError("Unexpected null value")
        return self

    def assert_json_items(self,path,expected):
        if not isinstance(expected,(tuple,list)): raise TypeError("Expected array")
        actual=pointer_get(self._json(),path)
        if not isinstance(actual,list) or not json_equal(actual,list(expected)): raise AssertionError("Unexpected JSON array")
        return self

    def assert_header_once(self,name):
        if len(self.response.headers.get_list(name))!=1: raise AssertionError("Expected one header")
        return self

    def assert_cache_directive(self,name,value=True):
        from .http_cache_policy import parse_directives
        header=self.response.headers.get("cache-control")
        if header is None or parse_directives(header).get(name.lower())!=value: raise AssertionError("Cache directive differs")
        return self

    def assert_vary(self,*names):
        actual={v.strip().lower() for v in self.response.headers.get("vary","").split(",") if v.strip()}
        if not {v.lower() for v in names}<=actual: raise AssertionError("Missing Vary fields")
        return self

    def assert_bytes(self,expected):
        if not isinstance(expected,bytes): raise TypeError("Expected bytes")
        if self.response.content!=expected: raise AssertionError("Unexpected response bytes")
        return self

    def assert_problem(self,status,*,title=None):
        self.assert_status(status).assert_content_type("application/problem+json")
        value=self._json()
        if not isinstance(value,dict) or type(value.get("status")) is not int or value["status"]!=status or not isinstance(value.get("title"),str) or (title is not None and value["title"]!=title):
            raise AssertionError("Unexpected problem document")
        return self
