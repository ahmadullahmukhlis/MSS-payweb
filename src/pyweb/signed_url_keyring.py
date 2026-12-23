"""Opt-in signed URL key rotation. Keys must be dedicated to URL signing.

Keep a retired key until its outstanding links expire; remove compromised keys
immediately. Key IDs are public metadata, never secret material.
"""
from types import MappingProxyType
from collections.abc import Mapping
from urllib.parse import urlsplit,parse_qsl
import re
from .security import Signer
from .signed_urls import SignedURLs

def signing_key_id(value):
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,32}",value):
        raise ValueError("Invalid signing key ID")
    return value

def signing_key_inventory(keys):
    if not isinstance(keys,Mapping) or not 1<=len(keys)<=8:
        raise ValueError("Expected 1 to 8 signing keys")
    result={}
    for key,value in keys.items():
        signing_key_id(key)
        if not isinstance(value,bytes) or not 32<=len(value)<=4096:
            raise ValueError("Invalid signing key")
        result[key]=value
    if len(set(result.values()))!=len(result):raise ValueError("Duplicate signing material")
    return MappingProxyType(result)

def signed_token_parts(token):
    if not isinstance(token,str) or len(token)>12000 or not token.isascii():
        raise ValueError("Invalid signed token")
    key,sep,body=token.partition(".")
    if not sep or not body:raise ValueError("Invalid signed token")
    return signing_key_id(key),body

class RotatingSigner:
    def __init__(self,keys,*,active):
        inventory=signing_key_inventory(keys)
        if signing_key_id(active) not in inventory:raise ValueError("Unknown active key")
        self._keys=inventory
        self.active=active
        self._signers=MappingProxyType({key:Signer(value) for key,value in inventory.items()})

    def sign(self,value,ttl=300):
        return self.active+"."+self._signers[self.active].sign(["pyweb:keyring:v1",self.active,value],ttl=ttl)

    def verify(self,token):
        key,body=signed_token_parts(token)
        signer=self._signers.get(key)
        if signer is None:raise ValueError("Invalid or expired signature")
        value=signer.verify(body)
        if not isinstance(value,list) or len(value)!=3 or value[:2]!=["pyweb:keyring:v1",key]:
            raise ValueError("Invalid or expired signature")
        return value[2]

    def catalog(self):
        return {"active":self.active,"accepted":tuple(sorted(self._keys))}

    def rotate(self,key,material):
        signing_key_id(key)
        if key in self._keys:raise ValueError("Key already registered")
        return RotatingSigner({**self._keys,key:material},active=key)

    def retire(self,key):
        signing_key_id(key)
        if key==self.active or key not in self._keys:raise ValueError("Cannot retire key")
        return RotatingSigner({k:v for k,v in self._keys.items() if k!=key},active=self.active)

class RotatingSignedURLs(SignedURLs):
    def __init__(self,keyring,*,scope,max_ttl=86400):
        if not isinstance(keyring,RotatingSigner):raise TypeError("Expected rotating signer")
        # Reuse the parent's URL canonicalization, scope and TTL checks.
        super().__init__(keyring._keys[keyring.active],scope=scope,max_ttl=max_ttl)
        self.signer=keyring

    def with_keyring(self,keyring):
        return RotatingSignedURLs(keyring,scope=self.scope,max_ttl=self.max_ttl)

    def verify_active(self,url):
        params=self.verify_url(url)
        pairs=parse_qsl(urlsplit(url).query,keep_blank_values=True,strict_parsing=True,max_num_fields=21)
        token=next(v for k,v in pairs if k=="signature")
        key,_=signed_token_parts(token)
        if key!=self.signer.active:raise ValueError("URL requires reissuance")
        return params
