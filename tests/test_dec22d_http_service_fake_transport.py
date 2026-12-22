from pyweb.http_service_fake_transport import *

def test_feature_1():
    fake=HttpFake('https://example.test')
    fake.respond('GET','/a',200,json={'ok':True})
    assert fake_route_key(fake,'get','/a')[0]=='GET'

def test_feature_2():
    fake=HttpFake('https://example.test')
    fake.respond('GET','/a',200,json={'ok':True})
    assert fake_respond_raw(fake,'GET','/raw',content=b'ok')[0]=='GET'

def test_feature_3():
    fake=HttpFake('https://example.test')
    fake.respond('GET','/a',200,json={'ok':True})
    assert fake_handle_fixture(fake,httpx.Request('GET','https://example.test/a')).status_code==200

def test_feature_4():
    fake=HttpFake('https://example.test')
    fake.respond('GET','/a',200,json={'ok':True})
    assert isinstance(fake_fixture_transport(fake),httpx.MockTransport)

def test_feature_5():
    fake=HttpFake('https://example.test')
    fake.respond('GET','/a',200,json={'ok':True})
    assert fake_request_urls(fake)==()

def test_feature_6():
    fake=HttpFake('https://example.test')
    fake.respond('GET','/a',200,json={'ok':True})
    assert fake_request_methods(fake)==()

def test_feature_7():
    fake=HttpFake('https://example.test')
    fake.respond('GET','/a',200,json={'ok':True})
    assert (fake.requests.append(httpx.Request('GET','https://example.test/a')),fake_assert_no_query(fake,'GET','/a'))[-1] is None

def test_feature_8():
    fake=HttpFake('https://example.test')
    fake.respond('GET','/a',200,json={'ok':True})
    assert fake_assert_request_origin(fake,'https://example.test') is None

def test_feature_9():
    fake=HttpFake('https://example.test')
    fake.respond('GET','/a',200,json={'ok':True})
    assert fake_fixture_summary(fake)['pending']==1

def test_feature_10():
    fake=HttpFake('https://example.test')
    fake.respond('GET','/a',200,json={'ok':True})
    assert fake_reset_fixtures(fake)==1
