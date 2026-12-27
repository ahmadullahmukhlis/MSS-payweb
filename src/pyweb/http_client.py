"""Fluent HTTP client for trusted service origins, backed by HTTPX."""
from .watcher_hooks import observed, run_scheduled
from .http_response_stream_budget import bounded_chunks
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
import math
import time
from urllib.parse import urlsplit, unquote
import httpx

RETRY_METHODS=frozenset(('GET','HEAD','OPTIONS'))
RETRY_STATUS=frozenset((429,502,503,504))


def _origin(url):
    if not isinstance(url,str) or any(c.isspace() or ord(c)<32 or c=='\\' for c in url):
        raise ValueError('Invalid service URL')
    parsed=urlsplit(url)
    try:port=parsed.port
    except ValueError:raise ValueError("Invalid service port") from None
    if port is not None and not 1<=port<=65535:raise ValueError("Invalid service port")
    if any(ord(c)==127 for c in url):raise ValueError("Invalid service URL")
    if (not parsed.hostname or parsed.username is not None or parsed.password is not None
        or parsed.query or parsed.fragment or not (parsed.scheme=='https' or
        (parsed.scheme=='http' and parsed.hostname in ('localhost','127.0.0.1','::1')))):
        raise ValueError('Use a trusted HTTPS or loopback HTTP service URL')
    return url.rstrip('/')


def _path(path):
    if not isinstance(path,str) or not path.startswith('/') or path.startswith('//') or any(
        c.isspace() or ord(c)<32 or c in '\\?#' for c in path):
        raise ValueError('Expected a relative service path beginning with /')
    for part in path.split('/'):
        import re
        if re.search(r"%(?![0-9a-fA-F]{2})",part):raise ValueError("Invalid service path encoding")
        try:decoded=unquote(part,errors="strict")
        except UnicodeError:raise ValueError("Invalid service path encoding") from None
        if decoded in ('.','..') or any(c in '/\\\\?#%' or ord(c)<32 or ord(c)==127 for c in decoded):
            raise ValueError('Invalid service path')
    if any(part in ('.','..') for part in path.split('/')):
        raise ValueError('Invalid service path')
    return path


def _seconds(value,*,low=.01,high=120):
    if type(value) not in (int,float) or not low<=value<=high or not math.isfinite(value):
        raise ValueError('Invalid duration')
    return value


def _retry_after_seconds(value):
    """Parse HTTP delta-seconds or an HTTP-date; ignore malformed hints."""
    from datetime import datetime, timezone
    from email.utils import parsedate_to_datetime
    if not value or len(value) > 128:
        return None
    if value.isascii() and value.isdecimal():
        return int(value)
    try:
        parsed = parsedate_to_datetime(value)
        if parsed is None or parsed.utcoffset() is None:
            return None
        return max(0, (parsed - datetime.now(timezone.utc)).total_seconds())
    except (ValueError, TypeError, OverflowError):
        return None


@dataclass(frozen=True)
class RequestOptions:
    headers: tuple=field(default=(),repr=False)
    timeout: float=15
    attempts: int=1
    delay: float=.2
    auth: object=field(default=None,repr=False)
    retry_after_limit: float | None = None
    retry_statuses: frozenset = RETRY_STATUS


class ServiceHttp:
    """Own a client at application scope; fluent variants borrow that client."""
    def __init__(self,base_url,*,client=None,_options=None):
        self.base=_origin(base_url)
        self._owned=client is None
        self.client=client if client is not None else httpx.Client(follow_redirects=False)
        self._options=_options or RequestOptions()

    def _clone(self,**changes):
        return ServiceHttp(self.base,client=self.client,_options=replace(self._options,**changes))

    def with_headers(self,headers):
        updated=httpx.Headers(self._options.headers)
        supplied=httpx.Headers(headers)
        if 'host' in supplied or 'proxy-authorization' in supplied:
            raise ValueError('Host and proxy authorization headers cannot be overridden')
        updated.update(supplied)
        return self._clone(headers=tuple(updated.multi_items()))

    def without_headers(self,*names):
        """Remove selected fluent headers without mutating the original options."""
        if any(not isinstance(name,str) or not name for name in names):
            raise ValueError("Invalid header selection")
        headers=httpx.Headers(self._options.headers)
        for name in names:
            if name in headers:del headers[name]
        return self._clone(headers=tuple(headers.multi_items()))

    def accept(self,media_type):
        """Select one explicit media type on a borrowed client variant."""
        import re
        if not isinstance(media_type,str) or len(media_type)>255 or not re.fullmatch(r"(?:[A-Za-z0-9!#$&^_.+-]+|\*)/(?:[A-Za-z0-9!#$&^_.+-]+|\*)",media_type):
            raise ValueError("Invalid media type")
        if media_type.startswith("*/") and media_type!="*/*":raise ValueError("Invalid media type")
        return self.with_headers({"Accept":media_type})

    def as_content_type(self,media_type):
        """Set a validated request Content-Type on a fluent client variant."""
        import re
        if not isinstance(media_type,str) or len(media_type)>255 or not re.fullmatch(r"[A-Za-z0-9!#$&^_.+-]+/[A-Za-z0-9!#$&^_.+-]+",media_type):
            raise ValueError("Invalid content type")
        return self.with_headers({"Content-Type":media_type})

    def accept_language(self,language):
        """Select one language tag without modifying the parent client."""
        import re
        if not isinstance(language,str) or len(language)>128 or not re.fullmatch(r"(?:[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*|\*)",language):
            raise ValueError("Invalid language tag")
        return self.with_headers({"Accept-Language":language})

    def accept_text(self):
        """Request plain text without changing the original client options."""
        return self.with_headers({"Accept":"text/plain"})

    def accept_json(self):
        """Request JSON responses without changing the original client options."""
        return self.with_headers({"Accept":"application/json"})

    def with_token(self,token):
        import re
        if not isinstance(token,str) or not 1<=len(token)<=8192 or not re.fullmatch(r"[A-Za-z0-9._~+/-]+=*",token):
            raise ValueError('Invalid bearer token')
        return self.with_headers({'Authorization':'Bearer '+token})._clone(auth=None)

    def if_none_match(self,etag):
        """Attach one entity tag or wildcard for conditional requests."""
        import re
        if not isinstance(etag,str) or len(etag)>512 or not re.fullmatch(r'(?:\*|(?:W/)?"[!#-~]*")',etag):
            raise ValueError("Invalid entity tag")
        return self.with_headers({"If-None-Match":etag})

    def if_modified_since(self,when):
        """Attach a timezone-aware HTTP date for cache revalidation."""
        from datetime import datetime,timezone
        from email.utils import format_datetime
        if not isinstance(when,datetime) or when.utcoffset() is None:
            raise ValueError("Expected timezone-aware datetime")
        return self.with_headers({"If-Modified-Since":format_datetime(when.astimezone(timezone.utc),usegmt=True)})

    def if_unmodified_since(self,when):
        from datetime import datetime,timezone
        from email.utils import format_datetime
        if not isinstance(when,datetime) or when.utcoffset() is None:raise ValueError("Expected aware datetime")
        return self.with_headers({"If-Unmodified-Since":format_datetime(when.astimezone(timezone.utc),usegmt=True)})

    def with_byte_range(self,start,end=None):
        if type(start) is not int or not 0<=start<2**63 or (end is not None and (type(end) is not int or not start<=end<2**63)):
            raise ValueError("Invalid byte range")
        return self.with_headers({"Range":f"bytes={start}-{'' if end is None else end}"})

    def with_user_agent(self,value):
        if not isinstance(value,str) or not 1<=len(value)<=512 or not value.isascii() or any(ord(c)<32 or ord(c)==127 for c in value):
            raise ValueError("Invalid user agent")
        return self.with_headers({"User-Agent":value})

    def with_content_language(self,language):
        import re
        if not isinstance(language,str) or len(language)>128 or not re.fullmatch(r"[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*",language):
            raise ValueError("Invalid content language")
        return self.with_headers({"Content-Language":language})

    def accept_charset(self,charset):
        import re
        if not isinstance(charset,str) or not re.fullmatch(r"[A-Za-z0-9._-]{1,64}",charset):
            raise ValueError("Invalid character set")
        return self.with_headers({"Accept-Charset":charset})

    def with_cache_max_age(self,seconds):
        if type(seconds) is not int or not 0<=seconds<=31536000:raise ValueError("Invalid cache age")
        return self.with_headers({"Cache-Control":f"max-age={seconds}"})

    def no_cache(self):
        return self.with_headers({"Cache-Control":"no-cache"})

    def no_store(self):
        return self.with_headers({"Cache-Control":"no-store"})

    def with_suffix_range(self,length):
        if type(length) is not int or not 1<=length<2**63:raise ValueError("Invalid suffix range")
        return self.with_headers({"Range":f"bytes=-{length}"})

    def with_prefer_minimal(self):
        return self.with_headers({"Prefer":"return=minimal"})

    def accept_problem_json(self):
        return self.accept("application/problem+json")

    def accept_xml(self):
        return self.accept("application/xml")

    def accept_csv(self):
        return self.accept("text/csv")

    def as_json(self):
        return self.as_content_type("application/json")

    def as_form(self):
        return self.as_content_type("application/x-www-form-urlencoded")

    def if_match(self,etag):
        """Set a strong entity tag or wildcard as an update precondition."""
        import re
        if not isinstance(etag,str) or len(etag)>512 or not re.fullmatch(r'(?:\*|"[!#-~]*")',etag):
            raise ValueError("Invalid strong entity tag")
        return self.with_headers({"If-Match":etag})

    def with_request_id(self,request_id):
        """Attach an explicit correlation identifier to a client variant."""
        import re
        if not isinstance(request_id,str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}",request_id):
            raise ValueError("Invalid request identifier")
        return self.with_headers({"X-Request-ID":request_id})

    def with_idempotency_key(self,key):
        """Attach an explicit visible-ASCII operation key to a client variant."""
        import re
        if not isinstance(key,str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,255}",key):
            raise ValueError("Invalid idempotency key")
        return self.with_headers({"Idempotency-Key":key})

    def with_prefer_representation(self):
        return self.with_headers({'Prefer': 'return=representation'})

    def with_prefer_async(self):
        return self.with_headers({'Prefer': 'respond-async'})

    def with_only_if_cached(self):
        return self.with_headers({'Cache-Control': 'only-if-cached'})

    def with_min_fresh(self, seconds):
        if type(seconds) is not int or not 0 <= seconds <= 31536000: raise ValueError('Invalid freshness')
        return self.with_headers({'Cache-Control': f'min-fresh={seconds}'})

    def with_max_stale(self, seconds):
        if type(seconds) is not int or not 0 <= seconds <= 31536000: raise ValueError('Invalid staleness')
        return self.with_headers({'Cache-Control': f'max-stale={seconds}'})

    def with_if_range(self, etag):
        import re
        if not isinstance(etag, str) or len(etag) > 512 or not re.fullmatch(r'"[!#-~]*"', etag): raise ValueError('Expected strong entity tag')
        return self.with_headers({'If-Range': etag})

    def accept_html(self):
        return self.accept('text/html')

    def accept_ndjson(self):
        return self.accept('application/x-ndjson')

    def as_octet_stream(self):
        return self.as_content_type('application/octet-stream')

    def as_text(self):
        return self.as_content_type('text/plain')

    def with_basic_auth(self,username,password):
        if not isinstance(username,str) or not isinstance(password,str):
            raise TypeError('Expected credentials')
        if ':' in username or any(ord(c)<32 for c in username+password):
            raise ValueError('Invalid Basic credentials')
        headers=httpx.Headers(self._options.headers)
        if 'authorization' in headers:del headers['authorization']
        return self._clone(headers=tuple(headers.multi_items()),auth=httpx.BasicAuth(username,password))

    def without_auth(self):
        """Remove fluent authorization configuration from a borrowed client variant."""
        headers=httpx.Headers(self._options.headers)
        if "authorization" in headers:del headers["authorization"]
        return self._clone(headers=tuple(headers.multi_items()),auth=None)

    def timeout(self,seconds):return self._clone(timeout=_seconds(seconds))
    def without_retry(self):
        """Disable configured retries without mutating the original client."""
        return self._clone(attempts=1)

    def retry(self,attempts=3,delay=.2):
        if type(attempts) is not int or not 1<=attempts<=5:
            raise ValueError('Invalid retry attempts')
        return self._clone(attempts=attempts,delay=_seconds(delay,low=0,high=5))

    def respect_retry_after(self, maximum=5):
        """Honor server retry hints within a caller-selected delay budget."""
        return self._clone(retry_after_limit=_seconds(maximum, low=0, high=120))

    def without_retry_after(self):
        return self._clone(retry_after_limit=None)

    def retry_on_statuses(self, *statuses):
        """Select retryable failure statuses; never change method safety policy."""
        if not statuses or any(type(code) is not int or not 400 <= code <= 599 for code in statuses):
            raise ValueError("Invalid retry statuses")
        return self._clone(retry_statuses=frozenset(statuses))

    @observed('http','request',http=True)
    def request(self,method,path,*,params=None,json=None,data=None,content=None):
        if not isinstance(method,str) or method.upper() not in ('GET','HEAD','OPTIONS','POST','PUT','PATCH','DELETE'):
            raise ValueError('Invalid HTTP method')
        method=method.upper()
        if sum(value is not None for value in (json,data,content))>1:
            raise ValueError('Select one request body format')
        url=self.base+_path(path)
        opts=self._options
        attempts=opts.attempts if method in RETRY_METHODS and all(v is None for v in (json,data,content)) else 1
        for i in range(attempts):
            delay = opts.delay
            try:
                response=self.client.request(method,url,params=params,json=json,data=data,content=content,
                    headers=opts.headers,timeout=opts.timeout,auth=opts.auth,follow_redirects=False)
            except (httpx.ConnectError,httpx.ConnectTimeout,httpx.ReadTimeout):
                if i+1==attempts:raise
            else:
                if response.status_code not in opts.retry_statuses or i+1==attempts:return response
                if opts.retry_after_limit is not None:
                    hint = _retry_after_seconds(response.headers.get("Retry-After"))
                    if hint is not None:
                        if hint > opts.retry_after_limit:
                            return response
                        delay = max(delay, hint)
                response.close()
            time.sleep(delay)
        raise AssertionError('Unreachable')

    @contextmanager
    def stream(self,path,*,params=None,max_bytes=8*1024*1024,max_chunks=100000):
        """Bound raw identity bytes; validate declared length on exhaustion."""
        if type(max_bytes) is not int or max_bytes<0:
            raise ValueError("Invalid stream byte budget")
        if type(max_chunks) is not int or not 1<=max_chunks<=1000000:
            raise ValueError("Invalid stream chunk budget")
        url=self.base+_path(path)
        opts=self._options
        headers=httpx.Headers(opts.headers)
        headers["Accept-Encoding"]="identity"
        with self.client.stream("GET",url,params=params,headers=headers,
                timeout=opts.timeout,auth=opts.auth,follow_redirects=False) as response:
            codings=response.headers.get_list("content-encoding")
            if codings and [v.strip().lower() for v in codings]!=["identity"]:
                raise ValueError("Unsupported stream content encoding")
            lengths=response.headers.get_list("content-length")
            if len(lengths)>1 or lengths and (not lengths[0].isascii()
                    or not lengths[0].isdecimal() or len(lengths[0])>20):
                raise ValueError("Invalid stream content length")
            expected=int(lengths[0]) if lengths else None
            if lengths and "transfer-encoding" in response.headers:
                raise ValueError("Conflicting response framing")
            if expected is not None and expected>max_bytes:
                raise ValueError("Stream byte budget exceeded")
            def raw():
                if response.is_stream_consumed:
                    yield response.content
                else:
                    yield from response.iter_raw()
            def checked():
                total=0
                for chunk in bounded_chunks(raw(),max_bytes=max_bytes,max_chunks=max_chunks):
                    total+=len(chunk)
                    if expected is not None and total>expected:
                        raise ValueError("Stream length mismatch")
                    yield chunk
                if expected is not None and total!=expected:
                    raise ValueError("Stream length mismatch")
            iterator=checked()
            try:yield response,iterator
            finally:iterator.close()

    def get_bytes(self,path,*,params=None,max_bytes=8*1024*1024,max_chunks=100000):
        """Download a successful response with bounded raw bytes and chunks."""
        with self.stream(path,params=params,max_bytes=max_bytes,max_chunks=max_chunks) as (response,chunks):
            response.raise_for_status()
            return b"".join(chunks)

    def get_json(self,path,*,params=None,max_bytes=8*1024*1024):
        """Decode a successful bounded response as strict JSON."""
        import json
        def invalid_constant(value):raise ValueError("Nonfinite JSON constant")
        def unique_pairs(pairs):
            result={}
            for key,value in pairs:
                if key in result:raise ValueError("Duplicate JSON field")
                result[key]=value
            return result
        def finite_float(value):
            number=float(value)
            if not math.isfinite(number):raise ValueError("Nonfinite JSON number")
            return number
        value=json.loads(self.get_bytes(path,params=params,max_bytes=max_bytes),
                         parse_constant=invalid_constant,object_pairs_hook=unique_pairs,parse_float=finite_float)
        json.dumps(value,ensure_ascii=False,allow_nan=False).encode("utf-8")
        return value

    def get_text(self,path,*,params=None,max_bytes=8*1024*1024):
        """Decode a successful bounded response as strict UTF-8 text."""
        return self.get_bytes(path,params=params,max_bytes=max_bytes).decode("utf-8",errors="strict")

    def head(self,path,**kwargs):return self.request('HEAD',path,**kwargs)
    def options(self,path,**kwargs):return self.request('OPTIONS',path,**kwargs)
    def get(self,path,**kwargs):return self.request('GET',path,**kwargs)
    def post(self,path,**kwargs):return self.request('POST',path,**kwargs)
    def put(self,path,**kwargs):return self.request('PUT',path,**kwargs)
    def patch(self,path,**kwargs):return self.request('PATCH',path,**kwargs)
    def delete(self,path,**kwargs):return self.request('DELETE',path,**kwargs)

    def close(self):
        if self._owned:self.client.close()

    def __enter__(self):return self
    def __exit__(self,*exc):self.close()

    def get_checked(self,path,**kwargs):
        response=self.get(path,**kwargs)
        response.raise_for_status()
        return response

    def post_json(self,path,value,**kwargs):
        return self.accept_json().post(path,json=value,**kwargs)

    def put_json(self,path,value,**kwargs):
        return self.accept_json().put(path,json=value,**kwargs)

    def patch_json(self,path,value,**kwargs):
        return self.accept_json().patch(path,json=value,**kwargs)

    def post_multipart(self, path, parts, **kwargs):
        from .http_client_multipart import send_multipart
        return send_multipart(self, "POST", path, parts, **kwargs)

    def put_multipart(self, path, parts, **kwargs):
        from .http_client_multipart import send_multipart
        return send_multipart(self, "PUT", path, parts, **kwargs)

    def patch_multipart(self, path, parts, **kwargs):
        from .http_client_multipart import send_multipart
        return send_multipart(self, "PATCH", path, parts, **kwargs)

    def post_form(self,path,value,**kwargs):
        return self.as_form().post(path,data=value,**kwargs)

    def post_bytes(self,path,value,**kwargs):
        if not isinstance(value,bytes): raise TypeError('Expected bytes')
        return self.as_octet_stream().post(path,content=value,**kwargs)

    def put_bytes(self,path,value,**kwargs):
        if not isinstance(value,bytes): raise TypeError('Expected bytes')
        return self.as_octet_stream().put(path,content=value,**kwargs)

    def post_text(self,path,value,**kwargs):
        if not isinstance(value,str): raise TypeError('Expected text')
        return self.as_text().post(path,content=value.encode('utf-8'),**kwargs)

    def get_many(self,paths,*,maximum=20):
        from itertools import islice
        if type(maximum) is not int or not 1<=maximum<=100 or isinstance(paths,(str,bytes)): raise ValueError('Invalid request batch')
        paths=tuple(islice(paths,maximum+1))
        if len(paths)>maximum: raise ValueError('Request budget exceeded')
        for path in paths: _path(path)
        return tuple(self.get(path) for path in paths)

    def get_pool(self, paths, *, maximum=20, workers=4):
        """Fetch a bounded batch concurrently, preserving input order."""
        from concurrent.futures import ThreadPoolExecutor
        from contextvars import copy_context
        from itertools import islice
        if type(maximum) is not int or not 1 <= maximum <= 100:
            raise ValueError("Invalid request budget")
        if type(workers) is not int or not 1 <= workers <= 16:
            raise ValueError("Invalid worker budget")
        if isinstance(paths, (str, bytes)):
            raise ValueError("Expected iterable of paths")
        selected = tuple(islice(paths, maximum + 1))
        if len(selected) > maximum:
            raise ValueError("Request budget exceeded")
        for path in selected:
            _path(path)
        if not selected:
            return ()
        with ThreadPoolExecutor(max_workers=min(workers, len(selected))) as executor:
            futures = [executor.submit(copy_context().run, self.get, path) for path in selected]
            try:
                return tuple(future.result() for future in futures)
            except BaseException:
                for future in futures:
                    future.cancel()
                raise

    def get_many_checked(self,paths,*,maximum=20):
        responses=self.get_many(paths,maximum=maximum)
        for response in responses: response.raise_for_status()
        return responses

    def accept_pdf(self):
        return self.accept("application/pdf")

    def accept_binary(self):
        return self.accept("application/octet-stream")

    def accept_event_stream(self):
        return self.accept("text/event-stream")

    def as_xml(self):
        return self.as_content_type("application/xml")

    def as_ndjson(self):
        return self.as_content_type("application/x-ndjson")

    def with_accept_encoding(self, *encodings):
        import re
        if not encodings or len(encodings) > 20 or any(not isinstance(x, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,32}|\\*", x) for x in encodings):
            raise ValueError("Invalid content codings")
        return self.with_headers({"Accept-Encoding": ", ".join(encodings)})

    def with_prefer_wait(self, seconds):
        if type(seconds) is not int or not 0 <= seconds <= 120:
            raise ValueError("Invalid wait preference")
        return self.with_headers({"Prefer": f"wait={seconds}"})

    def with_content_digest(self, data):
        import base64
        import hashlib
        if not isinstance(data, bytes):
            raise TypeError("Expected bytes")
        digest = base64.b64encode(hashlib.sha256(data).digest()).decode("ascii")
        return self.with_headers({"Content-Digest": f"sha-256=:{digest}:"})

    def with_no_transform(self):
        return self.with_headers({"Cache-Control": "no-transform"})

    def without_conditionals(self):
        return self.without_headers("If-Match", "If-None-Match", "If-Modified-Since", "If-Unmodified-Since", "If-Range")

    def request_checked(self,method,path,**kwargs):
        response=self.request(method,path,**kwargs)
        response.raise_for_status()
        return response

    def post_checked(self,path,**kwargs):
        return self.request_checked("POST",path,**kwargs)

    def put_checked(self,path,**kwargs):
        return self.request_checked("PUT",path,**kwargs)

    def patch_checked(self,path,**kwargs):
        return self.request_checked("PATCH",path,**kwargs)

    def delete_checked(self,path,**kwargs):
        return self.request_checked("DELETE",path,**kwargs)

    def head_checked(self,path,**kwargs):
        return self.request_checked("HEAD",path,**kwargs)

    def options_checked(self,path,**kwargs):
        return self.request_checked("OPTIONS",path,**kwargs)

    def get_object(self,path,*,params=None,max_bytes=1048576):
        value=self.get_json(path,params=params,max_bytes=max_bytes)
        if not isinstance(value,dict):
            raise ValueError("Expected JSON object")
        return value

    def get_array(self,path,*,params=None,max_bytes=1048576):
        value=self.get_json(path,params=params,max_bytes=max_bytes)
        if not isinstance(value,list):
            raise ValueError("Expected JSON array")
        return value

    def get_verified(self,path,expected_sha256,*,params=None,max_bytes=1048576):
        import hashlib,hmac,re
        if not isinstance(expected_sha256,str) or not re.fullmatch(r"[A-Fa-f0-9]{64}",expected_sha256):
            raise ValueError("Invalid SHA-256 digest")
        data=self.get_bytes(path,params=params,max_bytes=max_bytes)
        if not hmac.compare_digest(hashlib.sha256(data).hexdigest(),expected_sha256.lower()):
            raise ValueError("Response digest mismatch")
        return data
