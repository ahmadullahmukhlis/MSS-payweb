"""Strict URL-encoded forms with explicit duplicate-field semantics."""
import re
from urllib.parse import parse_qsl
from fastapi import HTTPException,Request

class FormData:
    def __init__(self,raw,*,max_bytes=65536,max_fields=100):
        if type(max_bytes) is not int or not 1<=max_bytes<=1048576 or type(max_fields) is not int or not 1<=max_fields<=1000:
            raise ValueError('Invalid form budget')
        if isinstance(raw,str): raw=raw.encode('ascii')
        if not isinstance(raw,bytes) or len(raw)>max_bytes: raise ValueError('Invalid or oversized form')
        text=raw.decode('ascii')
        if re.search(r'%(?![0-9A-Fa-f]{2})',text): raise ValueError('Invalid percent encoding')
        pairs=parse_qsl(text,keep_blank_values=True,strict_parsing=True,max_num_fields=max_fields,errors='strict')
        if any(not k or len(k)>256 or len(v)>65536 or any(ord(c)<32 or ord(c)==127 for c in k) for k,v in pairs):
            raise ValueError('Invalid form field')
        self._pairs=tuple(pairs)

    @classmethod
    async def from_request(cls,request:Request,*,max_bytes=65536,max_fields=100):
        if type(max_bytes) is not int or not 1<=max_bytes<=1048576 or type(max_fields) is not int or not 1<=max_fields<=1000:
            raise ValueError('Invalid form budget')
        headers=request.headers.getlist('content-type')
        if len(headers)!=1 or headers[0].split(';',1)[0].strip().lower()!='application/x-www-form-urlencoded':
            raise HTTPException(415,'URL-encoded form required')
        data=bytearray()
        async for chunk in request.stream():
            if len(data)+len(chunk)>max_bytes: raise HTTPException(413,'Form too large')
            data.extend(chunk)
        try: return cls(bytes(data),max_bytes=max_bytes,max_fields=max_fields)
        except (ValueError,UnicodeError): raise HTTPException(400,'Invalid form') from None

    def pairs(self):
        return self._pairs

    def keys(self):
        return tuple(dict.fromkeys(k for k,v in self._pairs))

    def values(self,key):
        return tuple(v for k,v in self._pairs if k==key)

    def one(self,key,default=None):
        values=self.values(key)
        if len(values)>1: raise ValueError('Duplicate form field')
        return values[0] if values else default

    def require(self,key):
        values=self.values(key)
        if len(values)!=1 or not values[0]: raise ValueError('Expected one nonempty form field')
        return values[0]

    def unique(self):
        return {key:self.one(key) for key in self.keys()}

    def multi(self):
        result={}
        for key,value in self._pairs: result.setdefault(key,[]).append(value)
        return result

    def only(self,*names):
        return tuple((k,v) for k,v in self._pairs if k in names)

    def without(self,*names):
        return tuple((k,v) for k,v in self._pairs if k not in names)

    def has(self,key):
        return key in self.keys()

    def count(self,key):
        return len(self.values(key))

    def duplicates(self):
        return tuple(key for key in self.keys() if self.count(key)>1)

    def missing(self,*keys):
        return tuple(key for key in keys if not self.has(key))

    def reject_unknown(self,*keys):
        if any(key not in keys for key in self.keys()): raise ValueError('Unexpected form field')
        return self

    def filled(self,key):
        value=self.one(key)
        return value is not None and bool(value.strip())

    def integer(self,key):
        value=self.require(key)
        if not re.fullmatch(r'[+-]?[0-9]{1,18}',value): raise ValueError('Expected integer form value')
        return int(value)

    def boolean(self,key):
        value=self.require(key).lower()
        if value in ('true','1','yes','on'): return True
        if value in ('false','0','no','off'): return False
        raise ValueError('Expected boolean form value')

    def choice(self,key,choices):
        if not isinstance(choices,(list,tuple,set,frozenset)) or not 1<=len(choices)<=1000: raise ValueError('Invalid choices')
        value=self.require(key)
        if value not in choices: raise ValueError('Invalid form choice')
        return value

    def validated(self,validator):
        from .validation import Validator
        if not isinstance(validator,Validator): raise TypeError('Expected Validator')
        return validator.validate(self.unique())
