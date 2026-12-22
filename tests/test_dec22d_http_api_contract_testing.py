from pyweb.http_api_contract_testing import *

def test_feature_1():
    import httpx
    from pydantic import BaseModel
    class Item(BaseModel):
        id:int
    response=httpx.Response(200,json={'id':1})
    assert assert_response_headers(response,{'content-type':'application/json'}) is response

def test_feature_2():
    import httpx
    from pydantic import BaseModel
    class Item(BaseModel):
        id:int
    response=httpx.Response(200,json={'id':1})
    assert assert_response_no_headers(response,'set-cookie') is response

def test_feature_3():
    import httpx
    from pydantic import BaseModel
    class Item(BaseModel):
        id:int
    response=httpx.Response(200,json={'id':1})
    assert assert_response_empty(httpx.Response(204)).status_code==204

def test_feature_4():
    import httpx
    from pydantic import BaseModel
    class Item(BaseModel):
        id:int
    response=httpx.Response(200,json={'id':1})
    assert assert_response_json_object(response)=={'id':1}

def test_feature_5():
    import httpx
    from pydantic import BaseModel
    class Item(BaseModel):
        id:int
    response=httpx.Response(200,json={'id':1})
    assert assert_response_json_keys(response,('id',))=={'id':1}

def test_feature_6():
    import httpx
    from pydantic import BaseModel
    class Item(BaseModel):
        id:int
    response=httpx.Response(200,json={'id':1})
    assert assert_response_json_subset(response,{'id':1})=={'id':1}

def test_feature_7():
    import httpx
    from pydantic import BaseModel
    class Item(BaseModel):
        id:int
    response=httpx.Response(200,json={'id':1})
    assert assert_response_location(httpx.Response(201,headers={'location':'/items/1'}),'/items/1').status_code==201

def test_feature_8():
    import httpx
    from pydantic import BaseModel
    class Item(BaseModel):
        id:int
    response=httpx.Response(200,json={'id':1})
    assert assert_response_etag(httpx.Response(200,headers={'etag':'"abc"'}),'"abc"')=='"abc"'

def test_feature_9():
    import httpx
    from pydantic import BaseModel
    class Item(BaseModel):
        id:int
    response=httpx.Response(200,json={'id':1})
    assert assert_response_cookie_flags(httpx.Response(200,headers={'set-cookie':'sid=abc; Secure; HttpOnly'}),'sid')=='sid'

def test_feature_10():
    import httpx
    from pydantic import BaseModel
    class Item(BaseModel):
        id:int
    response=httpx.Response(200,json={'id':1})
    assert assert_response_schema_list(httpx.Response(200,json=[{'id':1}]),Item)[0].id==1
