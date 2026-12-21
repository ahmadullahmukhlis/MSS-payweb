"""Time-limited, scoped signatures for read-only relative links."""
import re
from collections.abc import Mapping
from urllib.parse import urlencode, parse_qsl
from fastapi import Request, HTTPException
from .security import Signer

PATH = re.compile(r'/[A-Za-z0-9_./~-]{0,1023}\Z')
KEY = re.compile(r'[A-Za-z0-9_.~-]{1,80}\Z')
SCOPE = re.compile(r'[A-Za-z0-9_.:-]{1,100}\Z')
SIGNATURE = 'signature'


def _path(value):
    if not isinstance(value,str) or not PATH.fullmatch(value) or '//' in value or any(p in ('.','..') for p in value.split('/')):
        raise ValueError('Invalid signed URL path')
    return value


def _pairs(params):
    result={}
    for key,value in params:
        if not isinstance(key,str) or not KEY.fullmatch(key) or key==SIGNATURE or key in result:
            raise ValueError('Invalid or duplicate query key')
        if not isinstance(value,str) or len(value)>1024 or any(ord(c)<32 or ord(c)==127 for c in value):
            raise ValueError('Invalid query value')
        result[key]=value
        if len(result)>20:raise ValueError('Too many query fields')
    pairs=sorted(result.items())
    if len(urlencode(pairs))>2048:raise ValueError('Signed query too large')
    return pairs


class SignedURLs:
    """Use a dedicated secret and fixed application/purpose scope."""
    def __init__(self,key,*,scope,max_ttl=86400):
        if not isinstance(scope,str) or not SCOPE.fullmatch(scope):
            raise ValueError('Invalid signature scope')
        if not isinstance(key,bytes) or len(key)<32:
            raise ValueError('Expected at least 32 bytes of secret key material')
        if type(max_ttl) is not int or not 1<=max_ttl<=604800:
            raise ValueError('Invalid maximum lifetime')
        self.signer=Signer(key)
        self.scope=scope
        self.max_ttl=max_ttl

    def _payload(self,path,pairs):
        return ['pyweb:signed-url:v1',self.scope,'GET',path,[list(p) for p in pairs]]

    def temporary(self,path,params=None,*,ttl=300):
        path=_path(path)
        if type(ttl) is not int or not 1<=ttl<=self.max_ttl:
            raise ValueError('Invalid signed URL lifetime')
        if params is not None and not isinstance(params,Mapping):
            raise TypeError('Expected mapping of query strings')
        pairs=_pairs((params or {}).items())
        signature=self.signer.sign(self._payload(path,pairs),ttl=ttl)
        return path+'?'+urlencode(pairs+[(SIGNATURE,signature)])

    def verify(self,path,query,*,method='GET'):
        try:
            path=_path(path)
            if method!='GET' or not isinstance(query,str) or len(query)>16000 or not query.isascii():
                raise ValueError
            if re.search(r'%(?![0-9A-Fa-f]{2})',query):
                raise ValueError
            fields=parse_qsl(query,keep_blank_values=True,strict_parsing=True,
                max_num_fields=21,encoding='utf-8',errors='strict')
            signatures=[value for key,value in fields if key==SIGNATURE]
            if len(signatures)!=1 or len(signatures[0])>12000:
                raise ValueError
            pairs=_pairs((key,value) for key,value in fields if key!=SIGNATURE)
            payload=self.signer.verify(signatures[0])
            if payload!=self._payload(path,pairs):
                raise ValueError
            return dict(pairs)
        except (ValueError,TypeError,UnicodeError,OverflowError,RecursionError):
            raise ValueError('Invalid or expired signed URL') from None

    def verify_url(self,url,*,method='GET'):
        from urllib.parse import urlsplit
        if not isinstance(url,str) or not url.startswith('/') or url.startswith('//') or any(ord(c)<33 or ord(c)==127 for c in url) or len(url)>18000: raise ValueError('Invalid signed URL')
        parts=urlsplit(url)
        if parts.scheme or parts.netloc or parts.fragment: raise ValueError('Expected relative signed URL')
        return self.verify(parts.path,parts.query,method=method)

    def valid(self,url,*,method='GET'):
        try: self.verify_url(url,method=method)
        except ValueError: return False
        return True

    def verify_expected(self,url,expected,*,method='GET'):
        if not isinstance(expected,Mapping): raise TypeError('Expected parameter mapping')
        params=self.verify_url(url,method=method)
        if params!=dict(expected): raise ValueError('Signed parameters do not match')
        return params

    def verify_path(self,url,path,*,method='GET'):
        from urllib.parse import urlsplit
        params=self.verify_url(url,method=method)
        if urlsplit(url).path!=_path(path): raise ValueError('Signed path does not match')
        return params

    def verify_parameter(self,url,name,expected,*,method='GET'):
        params=self.verify_url(url,method=method)
        if not isinstance(expected,str) or name not in params or params[name]!=expected: raise ValueError('Signed parameter does not match')
        return params

    def temporary_many(self,requests,*,ttl=300):
        if not isinstance(requests,(tuple,list)) or not 1<=len(requests)<=100: raise ValueError('Invalid link batch')
        return tuple(self.temporary(path,params,ttl=ttl) for path,params in requests)

    def verify_many(self,urls,*,method='GET'):
        if not isinstance(urls,(tuple,list)) or not 1<=len(urls)<=100: raise ValueError('Invalid link batch')
        return tuple(self.verify_url(url,method=method) for url in urls)

    def temporary_route(self,router,name,*,path_params=None,query=None,ttl=300):
        if path_params is not None and not isinstance(path_params,Mapping): raise TypeError('Expected path parameters')
        return self.temporary(str(router.url_path_for(name,**(path_params or {}))),query,ttl=ttl)

    def temporary_from_query(self,path,query,*,ttl=300):
        if not isinstance(query,str) or len(query)>2048 or not query.isascii() or re.search(r'%(?![0-9A-Fa-f]{2})',query): raise ValueError('Invalid query')
        pairs=_pairs(parse_qsl(query,keep_blank_values=True,strict_parsing=True,max_num_fields=20,errors='strict'))
        return self.temporary(path,dict(pairs),ttl=ttl)

    def require_parameter(self,name,expected):
        if not isinstance(name,str) or not KEY.fullmatch(name) or name==SIGNATURE or not isinstance(expected,str): raise ValueError('Invalid signed parameter requirement')
        def dependency(request:Request):
            params=self.require(request)
            if params.get(name)!=expected: raise HTTPException(403,'Invalid signed URL',headers={'Cache-Control':'no-store'})
            return params
        return dependency

    def require(self,request:Request):
        """FastAPI dependency; validates raw path spelling and raw query bytes."""
        try:
            raw_path=request.scope.get('raw_path')
            if raw_path is None or raw_path.decode('ascii')!=request.scope.get('path'):
                raise ValueError
            query=request.scope.get('query_string',b'').decode('ascii')
            return self.verify(raw_path.decode('ascii'),query,method=request.method)
        except (ValueError,UnicodeError):
            raise HTTPException(403,'Invalid or expired signed URL',headers={'Cache-Control':'no-store'}) from None
