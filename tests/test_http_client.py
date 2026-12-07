import httpx
import pytest
from pyweb.http_client import ServiceHttp


def test_fluent_options_are_not_mutated():
    seen=[]
    def handler(request):
        seen.append(request)
        return httpx.Response(200,json={'ok':True})
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        service=ServiceHttp('https://service.example/v1',client=client)
        variant=service.with_headers({'X-App':'demo'}).with_token('secret').timeout(3)
        assert variant.get('/orders',params={'page':2}).json()=={'ok':True}
        assert seen[0].url.path=='/v1/orders' and seen[0].url.params['page']=='2'
        assert seen[0].headers['authorization']=='Bearer secret'
        assert seen[0].headers['x-app']=='demo'
        assert seen[0].extensions['timeout']['connect']==3
        service.get('/orders')
        assert 'authorization' not in seen[1].headers and 'x-app' not in seen[1].headers
        service.close();assert not client.is_closed


def test_retry_safe_read_only(monkeypatch):
    seen=[]
    monkeypatch.setattr('pyweb.http_client.time.sleep',lambda _:None)
    def handler(request):
        seen.append(request.method)
        return httpx.Response(503 if len(seen)<3 else 200)
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        assert ServiceHttp('https://service.example',client=client).retry(3).get('/health').status_code==200
    assert seen==['GET']*3
    seen.clear()
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        assert ServiceHttp('https://service.example',client=client).retry(3).post('/charge',json={'amount':1}).status_code==503
    assert seen==['POST']


def test_retry_transport_and_no_retry_auth_error(monkeypatch):
    seen=[]
    monkeypatch.setattr('pyweb.http_client.time.sleep',lambda _:None)
    def handler(request):
        seen.append(request)
        if len(seen)==1:raise httpx.ConnectError('offline',request=request)
        return httpx.Response(401)
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        assert ServiceHttp('https://service.example',client=client).retry(5).get('/health').status_code==401
    assert len(seen)==2


def test_no_redirect_even_injected_client():
    seen=[]
    def handler(request):
        seen.append(request)
        return httpx.Response(302,headers={'Location':'https://other.example/'})
    with httpx.Client(transport=httpx.MockTransport(handler),follow_redirects=True) as client:
        response=ServiceHttp('https://service.example',client=client).with_token('secret').get('/x')
        assert response.status_code==302
    assert len(seen)==1


def test_invalid_paths_and_settings():
    with httpx.Client(transport=httpx.MockTransport(lambda _:pytest.fail('unexpected HTTP call'))) as client:
        service=ServiceHttp('http://127.0.0.1:8000',client=client)
        for path in ('https://other.example','//other.example','/a/../b','/a?b=1','/a\\b'):
            with pytest.raises(ValueError):service.get(path)
        with pytest.raises(ValueError):service.with_headers({'Host':'other.example'})
        with pytest.raises(ValueError):service.with_token('a b')
        with pytest.raises(ValueError):service.timeout(0)
        with pytest.raises(ValueError):service.retry(6)
        with pytest.raises(ValueError):service.post('/x',json={},data={})
        with pytest.raises(ValueError):ServiceHttp('http://remote.example',client=client)


def test_auth_switch_and_json_payload():
    def handler(request):
        assert request.headers['authorization']=='Basic dXNlcjpwYXNz'
        assert request.content==b'{"amount":1}'
        return httpx.Response(201)
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        service=ServiceHttp('https://service.example',client=client).with_token('secret').with_basic_auth('user','pass')
        assert service.post('/orders',json={'amount':1}).status_code==201
