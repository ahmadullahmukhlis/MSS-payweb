import hashlib
import hmac
import re
from contextlib import contextmanager
from .http_client_origin_policy import OriginPolicy

def download_limits(maximum=10485760,chunk_size=65536):
    if type(maximum) is not int or not 1<=maximum<=1073741824 or type(chunk_size) is not int or not 1<=chunk_size<=1048576:raise ValueError('Invalid download budget')
    return maximum,chunk_size

def download_expected(expected):
    if not isinstance(expected,str) or not re.fullmatch(r'[a-fA-F0-9]{64}',expected):raise ValueError('Expected SHA-256 digest')
    return expected.lower()

def download_request(policy,url,headers=None):
    if not isinstance(policy,OriginPolicy):raise TypeError('Origin policy required')
    headers=dict(headers or {})
    if any(not isinstance(k,str) or not isinstance(v,str) or k.lower() in ('host',':authority','range','accept-encoding','content-length') for k,v in headers.items()):raise ValueError('Invalid download headers')
    return policy.check(url),{**headers,'Accept-Encoding':'identity'}

def download_response_metadata(response,maximum):
    download_limits(maximum)
    if response.status_code!=200:raise ValueError('Expected complete download')
    enc=response.headers.get_list('content-encoding')
    if enc and enc!=['identity']:raise ValueError('Unexpected encoded response')
    lengths=response.headers.get_list('content-length')
    if len(lengths)>1 or lengths and (not lengths[0].isascii() or not lengths[0].isdigit() or len(lengths[0])>19):raise ValueError('Invalid Content-Length')
    length=int(lengths[0]) if lengths else None
    if length is not None and length>maximum:raise ValueError('Download exceeds budget')
    return {'declared':length,'media_type':response.headers.get('content-type')}

def verified_download_chunks(response,*,expected,maximum=10485760,chunk_size=65536):
    maximum,chunk_size=download_limits(maximum,chunk_size);expected=download_expected(expected);meta=download_response_metadata(response,maximum);digest=hashlib.sha256();count=0
    for chunk in response.iter_bytes(chunk_size=chunk_size):
        count+=len(chunk)
        if count>maximum:raise ValueError('Download exceeds budget')
        digest.update(chunk);yield chunk
    if meta['declared'] is not None and count!=meta['declared']:raise ValueError('Download length mismatch')
    if not hmac.compare_digest(digest.hexdigest(),expected):raise ValueError('Download digest mismatch')

def open_download(client,policy,url,*,headers=None,maximum=10485760):
    url,headers=download_request(policy,url,headers)
    @contextmanager
    def stream():
        with client.stream('GET',url,headers=headers,follow_redirects=False) as response:
            download_response_metadata(response,maximum)
            yield response
    return stream()

def download_verified(client,policy,url,*,expected,maximum=10485760,headers=None):
    expected=download_expected(expected)
    with open_download(client,policy,url,headers=headers,maximum=maximum) as response:return b''.join(verified_download_chunks(response,expected=expected,maximum=maximum))

def download_to_disk(client,policy,url,disk,name,*,expected,maximum=10485760,headers=None,overwrite=False):
    if type(overwrite) is not bool:raise ValueError('Invalid overwrite policy')
    expected=download_expected(expected)
    with open_download(client,policy,url,headers=headers,maximum=maximum) as response:
        return disk.put_stream(name,verified_download_chunks(response,expected=expected,maximum=maximum),max_bytes=maximum,overwrite=overwrite)

def download_authorized(client,policy,url,disk,name,*,actor,authorize,**options):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor,url,name) is not True:raise PermissionError('Download denied')
    return download_to_disk(client,policy,url,disk,name,**options)

def download_report(client,policy,url,*,expected,maximum=10485760,headers=None):
    raw=download_verified(client,policy,url,expected=expected,maximum=maximum,headers=headers)
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
