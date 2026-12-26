"""Opt-in encrypted cache values. Keys and TTL metadata remain visible.

Does not prevent replay of an earlier authentic entry at the same key.
Use separate key material for each application and environment.
"""
import base64
import binascii
import json
import os
import re
from types import MappingProxyType
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag
from .storage_atomic_json_document import document_bytes, document_decode

_ID=re.compile(r"[A-Za-z0-9_-]{1,32}")


class EncryptedJsonCache:
    def __init__(self,cache,keys,*,active,namespace,max_bytes=65536,max_encoded=131072):
        if any(not callable(getattr(cache,n,None)) for n in ("get","put","forget")):
            raise TypeError("Expected cache backend")
        if (not isinstance(keys,dict) or not 1<=len(keys)<=8
                or any(not isinstance(k,str) or not _ID.fullmatch(k)
                       or type(v) is not bytes or len(v)!=32 for k,v in keys.items())
                or len(set(keys.values()))!=len(keys)
                or not isinstance(active,str) or active not in keys):
            raise ValueError("Invalid encryption key inventory")
        if (not isinstance(namespace,str) or not _ID.fullmatch(namespace)
                or type(max_bytes) is not int or not 1<=max_bytes<=1048576
                or type(max_encoded) is not int or not 64<=max_encoded<=2097152):
            raise ValueError("Invalid cache encryption policy")
        self.cache,self.active,self.namespace=cache,active,namespace
        self._keys=MappingProxyType(dict(keys))
        self.max_bytes,self.max_encoded=max_bytes,max_encoded

    def _aad(self,key,key_id):
        if (not isinstance(key,str) or not 1<=len(key)<=250
                or any(ord(c)<32 or ord(c)==127 for c in key)):
            raise ValueError("Invalid cache key")
        return json.dumps(["pyweb:encrypted-cache:v1",self.namespace,key,key_id],
                          ensure_ascii=True,separators=(",",":")).encode("ascii")

    def encode(self,key,value):
        aad=self._aad(key,self.active)
        raw=document_bytes(value,maximum=self.max_bytes)
        nonce=os.urandom(12)
        encrypted=AESGCM(self._keys[self.active]).encrypt(nonce,raw,aad)
        result="pwe1:"+self.active+":"+base64.b64encode(nonce+encrypted).decode("ascii")
        if len(result)>self.max_encoded:
            raise ValueError("Encrypted cache entry exceeds budget")
        return result

    def decode(self,key,encoded):
        if (not isinstance(encoded,str) or len(encoded)>self.max_encoded or not encoded.isascii()):
            raise ValueError("Invalid encrypted entry")
        parts=encoded.split(":",2)
        if len(parts)!=3 or parts[0]!="pwe1" or parts[1] not in self._keys:
            raise ValueError("Invalid encrypted entry")
        key_id=parts[1]
        try:
            data=base64.b64decode(parts[2],validate=True)
            if (base64.b64encode(data).decode("ascii")!=parts[2]
                    or not 29<=len(data)<=self.max_bytes+28):
                raise ValueError("Invalid encrypted entry")
            raw=AESGCM(self._keys[key_id]).decrypt(data[:12],data[12:],self._aad(key,key_id))
            return document_decode(raw,maximum=self.max_bytes)
        except (InvalidTag,binascii.Error,UnicodeError,RecursionError):
            raise ValueError("Invalid encrypted entry") from None

    def put(self,key,value,ttl=60):
        if type(ttl) is not int or not 1<=ttl<=2592000:
            raise ValueError("Invalid TTL")
        return self.cache.put(key,self.encode(key,value),ttl)

    def get(self,key,default=None):
        self._aad(key,self.active)
        value=self.cache.get(key)
        return default if value is None else self.decode(key,value)

    def forget(self,key):
        self._aad(key,self.active)
        return self.cache.forget(key)

    def key_status(self):
        return {"active":self.active,"accepted":tuple(sorted(self._keys))}


    def rotation_report(self,keys,*,maximum=500):
        """Authenticate present entries before reporting their key IDs.

        This inventory is observational, not an atomic backend snapshot.
        """
        from itertools import islice
        if isinstance(keys,(str,bytes)) or type(maximum) is not int or not 1<=maximum<=1000:
            raise ValueError("Invalid key inventory")
        rows=tuple(islice(keys,maximum+1))
        if len(rows)>maximum or any(not isinstance(key,str) for key in rows) or len(set(rows))!=len(rows):
            raise ValueError("Invalid key inventory")
        for key in rows:self._aad(key,self.active)
        result={}
        for key in rows:
            raw=self.cache.get(key)
            if raw is None:result[key]={"state":"missing"}
            else:
                try:self.decode(key,raw)
                except ValueError:result[key]={"state":"invalid"}
                else:
                    key_id=raw.split(":",2)[1]
                    result[key]={"state":"current" if key_id==self.active else "rotate","key_id":key_id}
        return result
