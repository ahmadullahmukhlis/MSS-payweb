import pytest
from pyweb.resource_responses import *
from pydantic import BaseModel
from pyweb.resources import Resource
class Fields(BaseModel):
    id:int
class Items(Resource):
    schema=Fields
r=ResourceResponse(Items)
class FakeQuery:
    def page(self,**kw):return {'total':1,'page':1,'per_page':20,'last_page':1,'data':[{'id':1}]}

def test_item():
    assert r.item({'id':1,'secret':'x'})=={'id':1}

def test_one():
    assert r.one({'id':1})=={'data':{'id':1}}

def test_collection():
    assert r.collection([{'id':1}])=={'data':[{'id':1}]}

def test_paginated():
    assert r.paginated(FakeQuery())['meta']['total']==1

def test_with_meta():
    assert r.with_meta({'meta':{'a':1}},{'b':2})['meta']=={'a':1,'b':2}

def test_with_links():
    assert r.with_links({}, {'self':'/items'})['links']['self']=='/items'

def test_envelope():
    assert r.envelope(3,'result')=={'result':3}

def test_response():
    assert r.response({'ok':True}).status_code==200

def test_created():
    assert r.created({'id':1},'/items/1').headers['location']=='/items/1'

def test_accepted():
    assert r.accepted({'id':1}).status_code==202

def test_private():
    assert r.private({'id':1}).headers['cache-control']=='private, no-store'

def test_empty():
    assert r.empty().body==b''
