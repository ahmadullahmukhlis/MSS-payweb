from pyweb.resources import Resource
from pydantic import BaseModel

class Public(BaseModel):
    id:int

class ItemResource(Resource):
    schema=Public

def test_one_or_null():
    assert ItemResource.one_or_null(None) == {'data':None}

def test_keyed_collection():
    assert ItemResource.keyed_collection({'a':{'id':1}}) == {'data':{'a':{'id':1}}}

def test_bounded_collection():
    assert ItemResource.bounded_collection([{'id':1}],limit=1) == {'data':[{'id':1}]}

def test_one_with_meta():
    assert ItemResource.one_with_meta({'id':1},meta={'v':1}) == {'data':{'id':1},'meta':{'v':1}}

def test_collection_with_meta():
    assert ItemResource.collection_with_meta([{'id':1}],meta={'v':1}) == {'data':[{'id':1}],'meta':{'v':1}}

def test_sparse_item():
    assert ItemResource.sparse_item({'id':1},['id']) == {'id':1}

def test_sparse_collection():
    assert ItemResource.sparse_collection([{'id':1}],['id']) == {'data':[{'id':1}]}

def test_collection_counted():
    assert ItemResource.collection_counted([{'id':1}]) == {'data':[{'id':1}],'meta':{'count':1}}

def test_from_simple_page():
    assert ItemResource.from_simple_page({'data':[{'id':1}],'page':1,'per_page':10,'has_more':False}) == {'data':[{'id':1}],'meta':{'page':1,'per_page':10,'has_more':False}}

def test_ndjson():
    assert list(ItemResource.ndjson([{'id':1}])) == ['{"id":1}\n']
