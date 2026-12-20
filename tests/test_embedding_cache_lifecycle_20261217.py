import pytest
from pyweb import ai_embedding_cache_adapter as m
class Cache:
    def __init__(self):self.data={}
    def get(self,k):return self.data.get(k)
    def put(self,k,v,ttl):self.data[k]=v
    def forget(self,k):self.data.pop(k,None)
class Provider:
    def __init__(self):self.calls=0
    def embed(self,text):self.calls+=1;return [1.0,2.0]
def adapter():return m.CachedEmbeddings(Provider(),Cache(),model_namespace="v1",dimensions=2)

def test_key_for():
    assert adapter().key_for("a")!=adapter().key_for("b")

def test_cached_vector():
    a=adapter();a.embed("a");assert a.cached_vector("a")==[1,2]

def test_has_embedding():
    assert not adapter().has_embedding("a")

def test_store_embedding():
    a=adapter();a.store_embedding("a",[3,4]);assert a.embed("a")==[3,4] and a.provider.calls==0

def test_refresh_embedding():
    a=adapter();a.embed("a");a.refresh_embedding("a");assert a.provider.calls==2

def test_forget_embedding():
    a=adapter();a.embed("a");a.forget_embedding("a");assert not a.has_embedding("a")

def test_embed_many():
    a=adapter();assert a.embed_many(["a","a"])=={"a":[1,2]} and a.provider.calls==1

def test_cached_many():
    a=adapter();a.embed("a");assert a.cached_many(["a","b"])=={"a":[1,2],"b":None}

def test_forget_many():
    a=adapter();a.embed("a");a.forget_many(["a"]);assert not a.has_embedding("a")

def test_with_namespace():
    a=adapter();a.embed("a");assert not a.with_namespace("v2").has_embedding("a")
