import httpx

from pyweb.security_response_secret_assertion import secret_variants, secret_locations, assert_private_response, assert_no_secret_headers, assert_no_secret_body, assert_no_store, assert_sensitive_response, assert_no_secret_redirect, assert_private_batch, privacy_report

def test_secret_variants():
    assert 'a%20b' in secret_variants('a b')


def test_secret_locations():
    assert secret_locations(httpx.Response(200,content=b'abc'),['abc'])['body']


def test_assert_private_response():
    assert assert_private_response(httpx.Response(200,content=b'ok'),['secret']).status_code==200


def test_assert_no_secret_headers():
    assert assert_no_secret_headers(httpx.Response(200),['secret']).status_code==200


def test_assert_no_secret_body():
    assert assert_no_secret_body(httpx.Response(200,content=b'ok'),['secret']).status_code==200


def test_assert_no_store():
    assert assert_no_store(httpx.Response(200,headers={'cache-control':'no-store'})).status_code==200


def test_assert_sensitive_response():
    assert assert_sensitive_response(httpx.Response(200,headers={'cache-control':'no-store'}),['secret']).status_code==200


def test_assert_no_secret_redirect():
    assert assert_no_secret_redirect(httpx.Response(302,headers={'location':'/home'}),['secret']).status_code==302


def test_assert_private_batch():
    assert len(assert_private_batch([httpx.Response(200)],['secret']))==1


def test_privacy_report():
    assert privacy_report(httpx.Response(200,content=b'secret'),['secret'])=={'safe':False,'body_exposed':True,'header_count':0}
