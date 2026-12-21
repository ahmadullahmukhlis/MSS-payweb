from pyweb.http_client import ServiceHttp

def test_get_checked():
    import httpx
    client=httpx.Client(transport=httpx.MockTransport(lambda req:httpx.Response(200,json={'method':req.method,'path':req.url.path,'accept':req.headers.get('accept'),'type':req.headers.get('content-type'),'body':req.content.decode()})))
    h=ServiceHttp('https://example.test',client=client)
    assert h.get_checked('/a').status_code==200

def test_post_json():
    import httpx
    client=httpx.Client(transport=httpx.MockTransport(lambda req:httpx.Response(200,json={'method':req.method,'path':req.url.path,'accept':req.headers.get('accept'),'type':req.headers.get('content-type'),'body':req.content.decode()})))
    h=ServiceHttp('https://example.test',client=client)
    assert h.post_json('/a',{'x':1}).json()['method']=='POST'

def test_put_json():
    import httpx
    client=httpx.Client(transport=httpx.MockTransport(lambda req:httpx.Response(200,json={'method':req.method,'path':req.url.path,'accept':req.headers.get('accept'),'type':req.headers.get('content-type'),'body':req.content.decode()})))
    h=ServiceHttp('https://example.test',client=client)
    assert h.put_json('/a',{'x':1}).json()['method']=='PUT'

def test_patch_json():
    import httpx
    client=httpx.Client(transport=httpx.MockTransport(lambda req:httpx.Response(200,json={'method':req.method,'path':req.url.path,'accept':req.headers.get('accept'),'type':req.headers.get('content-type'),'body':req.content.decode()})))
    h=ServiceHttp('https://example.test',client=client)
    assert h.patch_json('/a',{'x':1}).json()['method']=='PATCH'

def test_post_form():
    import httpx
    client=httpx.Client(transport=httpx.MockTransport(lambda req:httpx.Response(200,json={'method':req.method,'path':req.url.path,'accept':req.headers.get('accept'),'type':req.headers.get('content-type'),'body':req.content.decode()})))
    h=ServiceHttp('https://example.test',client=client)
    assert h.post_form('/a',{'x':'1'}).json()['body']=='x=1'

def test_post_bytes():
    import httpx
    client=httpx.Client(transport=httpx.MockTransport(lambda req:httpx.Response(200,json={'method':req.method,'path':req.url.path,'accept':req.headers.get('accept'),'type':req.headers.get('content-type'),'body':req.content.decode()})))
    h=ServiceHttp('https://example.test',client=client)
    assert h.post_bytes('/a',b'x').json()['type']=='application/octet-stream'

def test_put_bytes():
    import httpx
    client=httpx.Client(transport=httpx.MockTransport(lambda req:httpx.Response(200,json={'method':req.method,'path':req.url.path,'accept':req.headers.get('accept'),'type':req.headers.get('content-type'),'body':req.content.decode()})))
    h=ServiceHttp('https://example.test',client=client)
    assert h.put_bytes('/a',b'x').json()['body']=='x'

def test_post_text():
    import httpx
    client=httpx.Client(transport=httpx.MockTransport(lambda req:httpx.Response(200,json={'method':req.method,'path':req.url.path,'accept':req.headers.get('accept'),'type':req.headers.get('content-type'),'body':req.content.decode()})))
    h=ServiceHttp('https://example.test',client=client)
    assert h.post_text('/a','text').json()['body']=='text'

def test_get_many():
    import httpx
    client=httpx.Client(transport=httpx.MockTransport(lambda req:httpx.Response(200,json={'method':req.method,'path':req.url.path,'accept':req.headers.get('accept'),'type':req.headers.get('content-type'),'body':req.content.decode()})))
    h=ServiceHttp('https://example.test',client=client)
    assert len(h.get_many(['/a','/b']))==2

def test_get_many_checked():
    import httpx
    client=httpx.Client(transport=httpx.MockTransport(lambda req:httpx.Response(200,json={'method':req.method,'path':req.url.path,'accept':req.headers.get('accept'),'type':req.headers.get('content-type'),'body':req.content.decode()})))
    h=ServiceHttp('https://example.test',client=client)
    assert h.get_many_checked(['/a'])[0].json()['path']=='/a'
