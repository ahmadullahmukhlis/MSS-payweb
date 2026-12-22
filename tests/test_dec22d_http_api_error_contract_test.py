from pyweb.http_api_error_contract_test import *

def test_feature_1():
    import httpx
    response=httpx.Response(422,json={'errors':{'name':['required']}},headers={'cache-control':'no-store','x-request-id':'abc'})
    assert error_validation_map(response)=={'name':['required']}

def test_feature_2():
    import httpx
    response=httpx.Response(422,json={'errors':{'name':['required']}},headers={'cache-control':'no-store','x-request-id':'abc'})
    assert assert_error_fields(response,('name',))=={'name':['required']}

def test_feature_3():
    import httpx
    response=httpx.Response(422,json={'errors':{'name':['required']}},headers={'cache-control':'no-store','x-request-id':'abc'})
    assert assert_error_message(response,'name','required')['name']==['required']

def test_feature_4():
    import httpx
    response=httpx.Response(422,json={'errors':{'name':['required']}},headers={'cache-control':'no-store','x-request-id':'abc'})
    assert assert_error_media(response) is response

def test_feature_5():
    import httpx
    response=httpx.Response(422,json={'errors':{'name':['required']}},headers={'cache-control':'no-store','x-request-id':'abc'})
    assert assert_problem_detail(httpx.Response(404,json={'status':404,'type':'about:blank','title':'Not found'},headers={'content-type':'application/problem+json'}),status=404,type_uri='about:blank',title='Not found')['status']==404

def test_feature_6():
    import httpx
    response=httpx.Response(422,json={'errors':{'name':['required']}},headers={'cache-control':'no-store','x-request-id':'abc'})
    assert assert_error_private(response,status=422)['errors']=={'name':['required']}

def test_feature_7():
    import httpx
    response=httpx.Response(422,json={'errors':{'name':['required']}},headers={'cache-control':'no-store','x-request-id':'abc'})
    assert assert_error_no_text(response,'secret-value',status=422)['errors']=={'name':['required']}

def test_feature_8():
    import httpx
    response=httpx.Response(422,json={'errors':{'name':['required']}},headers={'cache-control':'no-store','x-request-id':'abc'})
    assert assert_error_request_id(response,'abc',status=422)['errors']=={'name':['required']}

def test_feature_9():
    import httpx
    response=httpx.Response(422,json={'errors':{'name':['required']}},headers={'cache-control':'no-store','x-request-id':'abc'})
    assert assert_error_retry_after(httpx.Response(429,json={},headers={'retry-after':'5'}),minimum=2)==5

def test_feature_10():
    import httpx
    response=httpx.Response(422,json={'errors':{'name':['required']}},headers={'cache-control':'no-store','x-request-id':'abc'})
    assert assert_error_challenge(httpx.Response(401,json={},headers={'www-authenticate':'Bearer'}),'Bearer')=={}
