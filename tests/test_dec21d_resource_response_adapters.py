from pyweb.resource_responses import ResourceResponse

def test_bounded_collection_response():
    from pyweb.resources import Resource
    from pydantic import BaseModel
    class Schema(BaseModel):
        id:int
    class Item(Resource):
        schema=Schema
    rr=ResourceResponse(Item)
    assert rr.bounded_collection_response([{'id':1}],limit=1).status_code==200

def test_one_or_null_response():
    from pyweb.resources import Resource
    from pydantic import BaseModel
    class Schema(BaseModel):
        id:int
    class Item(Resource):
        schema=Schema
    rr=ResourceResponse(Item)
    assert rr.one_or_null_response(None).body==b'{"data":null}'

def test_keyed_collection_response():
    from pyweb.resources import Resource
    from pydantic import BaseModel
    class Schema(BaseModel):
        id:int
    class Item(Resource):
        schema=Schema
    rr=ResourceResponse(Item)
    assert rr.keyed_collection_response({'a':{'id':1}}).status_code==200

def test_sparse_item_response():
    from pyweb.resources import Resource
    from pydantic import BaseModel
    class Schema(BaseModel):
        id:int
    class Item(Resource):
        schema=Schema
    rr=ResourceResponse(Item)
    assert rr.sparse_item_response({'id':1},['id']).body==b'{"id":1}'

def test_sparse_collection_response():
    from pyweb.resources import Resource
    from pydantic import BaseModel
    class Schema(BaseModel):
        id:int
    class Item(Resource):
        schema=Schema
    rr=ResourceResponse(Item)
    assert rr.sparse_collection_response([{'id':1}],['id']).status_code==200

def test_collection_with_meta_response():
    from pyweb.resources import Resource
    from pydantic import BaseModel
    class Schema(BaseModel):
        id:int
    class Item(Resource):
        schema=Schema
    rr=ResourceResponse(Item)
    assert rr.collection_with_meta_response([],{'total':0}).status_code==200

def test_one_with_meta_response():
    from pyweb.resources import Resource
    from pydantic import BaseModel
    class Schema(BaseModel):
        id:int
    class Item(Resource):
        schema=Schema
    rr=ResourceResponse(Item)
    assert rr.one_with_meta_response({'id':1},{'version':1}).status_code==200

def test_from_page_response():
    from pyweb.resources import Resource
    from pydantic import BaseModel
    class Schema(BaseModel):
        id:int
    class Item(Resource):
        schema=Schema
    rr=ResourceResponse(Item)
    assert rr.from_page_response({'data':[],'total':0,'page':1,'per_page':20,'last_page':0}).status_code==200

def test_from_simple_page_response():
    from pyweb.resources import Resource
    from pydantic import BaseModel
    class Schema(BaseModel):
        id:int
    class Item(Resource):
        schema=Schema
    rr=ResourceResponse(Item)
    assert rr.from_simple_page_response({'data':[],'page':1,'per_page':20,'has_more':False}).status_code==200

def test_ndjson_response():
    from pyweb.resources import Resource
    from pydantic import BaseModel
    class Schema(BaseModel):
        id:int
    class Item(Resource):
        schema=Schema
    rr=ResourceResponse(Item)
    assert rr.ndjson_response([{'id':1}]).media_type=='application/x-ndjson'
