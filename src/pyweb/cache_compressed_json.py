"""Adaptive zlib compression for non-sensitive JSON cache values.

Do not combine secrets with attacker-controlled data in a compressed entry.
"""
import base64
import binascii
import zlib
from .storage_atomic_json_document import document_bytes, document_decode


class CompressedJsonCache:
    def __init__(self,cache,*,max_bytes=1048576,max_encoded=1048576,threshold=1024,level=6):
        if any(not callable(getattr(cache,n,None)) for n in ("get","put","forget")):
            raise TypeError("Expected cache backend")
        if (type(max_bytes) is not int or not 1<=max_bytes<=16777216
                or type(max_encoded) is not int or not 16<=max_encoded<=16777216
                or type(threshold) is not int or not 0<=threshold<=max_bytes
                or type(level) is not int or not 1<=level<=9):
            raise ValueError("Invalid compression budget")
        self.cache,self.max_bytes,self.max_encoded=cache,max_bytes,max_encoded
        self.threshold,self.level=threshold,level

    def encode(self,value):
        raw=document_bytes(value,maximum=self.max_bytes)
        mode,data="raw",raw
        if len(raw)>=self.threshold:
            compressed=zlib.compress(raw,self.level)
            if len(compressed)<len(raw):
                mode,data="zlib",compressed
        result="pwc1:"+mode+":"+base64.b64encode(data).decode("ascii")
        if len(result)>self.max_encoded:
            raise ValueError("Encoded cache value exceeds budget")
        return result

    def decode(self,encoded):
        if (not isinstance(encoded,str) or len(encoded)>self.max_encoded
                or not encoded.isascii()):
            raise ValueError("Invalid compressed cache entry")
        parts=encoded.split(":",2)
        if len(parts)!=3 or parts[0]!="pwc1" or parts[1] not in ("raw","zlib"):
            raise ValueError("Unsupported cache encoding")
        try:
            raw=base64.b64decode(parts[2],validate=True)
            if base64.b64encode(raw).decode("ascii")!=parts[2]:
                raise ValueError("Noncanonical base64")
            if parts[1]=="zlib":
                decoder=zlib.decompressobj()
                raw=decoder.decompress(raw,self.max_bytes+1)
                if (len(raw)>self.max_bytes or not decoder.eof
                        or decoder.unused_data or decoder.unconsumed_tail):
                    raise ValueError("Invalid or oversized compressed stream")
            return document_decode(raw,maximum=self.max_bytes)
        except (binascii.Error,zlib.error,UnicodeError,RecursionError):
            raise ValueError("Invalid compressed cache entry") from None

    def put(self,key,value,ttl=60):
        if type(ttl) is not int or not 1<=ttl<=2592000:
            raise ValueError("Invalid TTL")
        return self.cache.put(key,self.encode(value),ttl)

    def get(self,key,default=None):
        encoded=self.cache.get(key)
        return default if encoded is None else self.decode(encoded)

    def forget(self,key):
        return self.cache.forget(key)


    def put_many(self,values,*,ttl=60,maximum_total=16777216):
        """Encode all entries before writing; backend writes are not atomic."""
        if not isinstance(values,dict) or len(values)>500:
            raise ValueError("Invalid batch")
        if type(ttl) is not int or not 1<=ttl<=2592000 or type(maximum_total) is not int or not 1<=maximum_total<=67108864:
            raise ValueError("Invalid batch budget")
        encoded={}
        size=0
        for key,value in values.items():
            if not isinstance(key,str) or not 1<=len(key)<=1024:raise ValueError("Invalid key")
            raw=self.encode(value)
            size+=len(raw)
            if size>maximum_total:raise ValueError("Encoded batch exceeds budget")
            encoded[key]=raw
        for key,raw in encoded.items():self.cache.put(key,raw,ttl)
        return {"count":len(encoded),"encoded_bytes":size}

    def has(self,key):
        encoded=self.cache.get(key)
        if encoded is None:return False
        self.decode(encoded)
        return True

    def get_many(self,keys,*,maximum_total=16777216):
        if not isinstance(keys,(list,tuple)) or len(keys)>500 or any(not isinstance(k,str) or not 1<=len(k)<=1024 for k in keys) or len(set(keys))!=len(keys):raise ValueError("Invalid keys")
        if type(maximum_total) is not int or not 1<=maximum_total<=67108864:raise ValueError("Invalid budget")
        rows={};total=0
        for key in keys:
            encoded=self.cache.get(key)
            if encoded is not None:
                if not isinstance(encoded,str):raise ValueError("Invalid compressed cache entry")
                total+=len(encoded)
                if total>maximum_total:raise ValueError("Batch exceeds budget")
                rows[key]=self.decode(encoded)
        return rows

    def forget_many(self,keys):
        if not isinstance(keys,(list,tuple)) or len(keys)>500 or any(not isinstance(k,str) or not 1<=len(k)<=1024 for k in keys) or len(set(keys))!=len(keys):raise ValueError("Invalid keys")
        return {key:self.forget(key) for key in keys}

    def inspect(self,key):
        encoded=self.cache.get(key)
        if encoded is None:return None
        value=self.decode(encoded)
        return {"mode":encoded.split(":",2)[1],"encoded_bytes":len(encoded),"decoded_bytes":len(document_bytes(value,maximum=self.max_bytes))}

    def remember(self,key,loader,*,ttl=60):
        from .orm_tools import sync_call
        if not callable(loader) or type(ttl) is not int or not 1<=ttl<=2592000:raise ValueError("Invalid loader policy")
        encoded=self.cache.get(key)
        if encoded is not None:return self.decode(encoded)
        value=sync_call(loader)
        self.put(key,value,ttl)
        return value
