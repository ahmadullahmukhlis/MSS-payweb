from pyweb.resources import Resource

def test_from_cursor_page():
    from pydantic import BaseModel
    class Item(BaseModel):
        id:int
        name:str='A'
    class R(Resource):
        schema=Item
    item={'id':1}
    assert R.from_cursor_page({'data':[item],'per_page':1,'has_more':True,'next_cursor':'abc'})['meta']['next_cursor']=='abc'

def test_cursor_paginated():
    from pydantic import BaseModel
    class Item(BaseModel):
        id:int
        name:str='A'
    class R(Resource):
        schema=Item
    item={'id':1}
    assert R.cursor_paginated(type('P',(),{'page':lambda *a,**k:{'data':[item],'per_page':1,'has_more':False,'next_cursor':None}})(),None,None)['data']==[{'id':1,'name':'A'}]

def test_public_fields():
    from pydantic import BaseModel
    class Item(BaseModel):
        id:int
        name:str='A'
    class R(Resource):
        schema=Item
    item={'id':1}
    assert R.public_fields(item)==('id','name')

def test_without_fields():
    from pydantic import BaseModel
    class Item(BaseModel):
        id:int
        name:str='A'
    class R(Resource):
        schema=Item
    item={'id':1}
    assert R.without_fields(item,['name'])=={'id':1}

def test_key_by():
    from pydantic import BaseModel
    class Item(BaseModel):
        id:int
        name:str='A'
    class R(Resource):
        schema=Item
    item={'id':1}
    assert R.key_by([item],'id')=={'data':{'1':{'id':1,'name':'A'}}}

def test_group_by():
    from pydantic import BaseModel
    class Item(BaseModel):
        id:int
        name:str='A'
    class R(Resource):
        schema=Item
    item={'id':1}
    assert R.group_by([item],'name')['data']['A'][0]['id']==1

def test_pluck():
    from pydantic import BaseModel
    class Item(BaseModel):
        id:int
        name:str='A'
    class R(Resource):
        schema=Item
    item={'id':1}
    assert R.pluck([item],'id')==[1]

def test_json_bytes():
    from pydantic import BaseModel
    class Item(BaseModel):
        id:int
        name:str='A'
    class R(Resource):
        schema=Item
    item={'id':1}
    assert b'"id":1' in R.json_bytes(item).replace(b' ',b'')

def test_collection_chunks():
    from pydantic import BaseModel
    class Item(BaseModel):
        id:int
        name:str='A'
    class R(Resource):
        schema=Item
    item={'id':1}
    assert len(list(R.collection_chunks([item,item],size=1)))==2

def test_one_with_links():
    from pydantic import BaseModel
    class Item(BaseModel):
        id:int
        name:str='A'
    class R(Resource):
        schema=Item
    item={'id':1}
    assert R.one_with_links(item,{'self':'/items/1'})['links']=={'self':'/items/1'}
