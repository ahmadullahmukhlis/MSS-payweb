from pyweb.test_response import TestResponse

def test_assert_status_in():
    import httpx
    t=TestResponse(httpx.Response(200,json={'data':[1,2],'ok':True},headers={'Cache-Control':'no-store'}))
    assert t.assert_status_in(200,201) is t

def test_assert_client_error():
    import httpx
    t=TestResponse(httpx.Response(200,json={'data':[1,2],'ok':True},headers={'Cache-Control':'no-store'}))
    assert TestResponse(httpx.Response(404)).assert_client_error().response.status_code==404

def test_assert_server_error():
    import httpx
    t=TestResponse(httpx.Response(200,json={'data':[1,2],'ok':True},headers={'Cache-Control':'no-store'}))
    assert TestResponse(httpx.Response(503)).assert_server_error().response.status_code==503

def test_assert_see():
    import httpx
    t=TestResponse(httpx.Response(200,json={'data':[1,2],'ok':True},headers={'Cache-Control':'no-store'}))
    assert t.assert_see('data') is t

def test_assert_dont_see():
    import httpx
    t=TestResponse(httpx.Response(200,json={'data':[1,2],'ok':True},headers={'Cache-Control':'no-store'}))
    assert t.assert_dont_see('password') is t

def test_assert_json_keys():
    import httpx
    t=TestResponse(httpx.Response(200,json={'data':[1,2],'ok':True},headers={'Cache-Control':'no-store'}))
    assert t.assert_json_keys('data','ok') is t

def test_assert_exact_json_keys():
    import httpx
    t=TestResponse(httpx.Response(200,json={'data':[1,2],'ok':True},headers={'Cache-Control':'no-store'}))
    assert t.assert_exact_json_keys('data','ok') is t

def test_assert_json_contains():
    import httpx
    t=TestResponse(httpx.Response(200,json={'data':[1,2],'ok':True},headers={'Cache-Control':'no-store'}))
    assert t.assert_json_contains('/data',2) is t

def test_assert_content_type():
    import httpx
    t=TestResponse(httpx.Response(200,json={'data':[1,2],'ok':True},headers={'Cache-Control':'no-store'}))
    assert t.assert_content_type('application/json') is t

def test_assert_no_store():
    import httpx
    t=TestResponse(httpx.Response(200,json={'data':[1,2],'ok':True},headers={'Cache-Control':'no-store'}))
    assert t.assert_no_store() is t
