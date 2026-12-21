from pyweb.signed_urls import SignedURLs

def test_verify_url():
    from urllib.parse import urlsplit
    links=SignedURLs(b'x'*32,scope='tests')
    url=links.temporary('/items',{'id':'7'})
    assert links.verify_url(url)=={'id':'7'}

def test_valid():
    from urllib.parse import urlsplit
    links=SignedURLs(b'x'*32,scope='tests')
    url=links.temporary('/items',{'id':'7'})
    assert links.valid(url) and not links.valid('/items')

def test_verify_expected():
    from urllib.parse import urlsplit
    links=SignedURLs(b'x'*32,scope='tests')
    url=links.temporary('/items',{'id':'7'})
    assert links.verify_expected(url,{'id':'7'})=={'id':'7'}

def test_verify_path():
    from urllib.parse import urlsplit
    links=SignedURLs(b'x'*32,scope='tests')
    url=links.temporary('/items',{'id':'7'})
    assert links.verify_path(url,'/items')=={'id':'7'}

def test_verify_parameter():
    from urllib.parse import urlsplit
    links=SignedURLs(b'x'*32,scope='tests')
    url=links.temporary('/items',{'id':'7'})
    assert links.verify_parameter(url,'id','7')=={'id':'7'}

def test_temporary_many():
    from urllib.parse import urlsplit
    links=SignedURLs(b'x'*32,scope='tests')
    url=links.temporary('/items',{'id':'7'})
    assert len(links.temporary_many([('/a',{}),('/b',{})]))==2

def test_verify_many():
    from urllib.parse import urlsplit
    links=SignedURLs(b'x'*32,scope='tests')
    url=links.temporary('/items',{'id':'7'})
    assert links.verify_many([url])==({'id':'7'},)

def test_temporary_route():
    from urllib.parse import urlsplit
    links=SignedURLs(b'x'*32,scope='tests')
    url=links.temporary('/items',{'id':'7'})
    from pyweb.core import Router
    router=Router()
    router.get('/items/{id}',lambda id:id,name='items')
    assert links.valid(links.temporary_route(router,'items',path_params={'id':'7'}))

def test_temporary_from_query():
    from urllib.parse import urlsplit
    links=SignedURLs(b'x'*32,scope='tests')
    url=links.temporary('/items',{'id':'7'})
    assert links.verify_url(links.temporary_from_query('/items','id=7'))=={'id':'7'}

def test_require_parameter():
    from urllib.parse import urlsplit
    links=SignedURLs(b'x'*32,scope='tests')
    url=links.temporary('/items',{'id':'7'})
    assert callable(links.require_parameter('id','7'))
