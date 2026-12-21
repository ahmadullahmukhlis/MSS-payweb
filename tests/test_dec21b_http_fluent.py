from pyweb.http_client import ServiceHttp

def test_with_prefer_representation():
    import httpx
    with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, json=dict(request.headers)))) as client:
        service = ServiceHttp('https://example.test', client=client)
        assert service.with_prefer_representation().get('/').json()["prefer"] == "return=representation"
        assert "prefer" not in dict(service._options.headers)

def test_with_prefer_async():
    import httpx
    with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, json=dict(request.headers)))) as client:
        service = ServiceHttp('https://example.test', client=client)
        assert service.with_prefer_async().get('/').json()["prefer"] == "respond-async"
        assert "prefer" not in dict(service._options.headers)

def test_with_only_if_cached():
    import httpx
    with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, json=dict(request.headers)))) as client:
        service = ServiceHttp('https://example.test', client=client)
        assert service.with_only_if_cached().get('/').json()["cache-control"] == "only-if-cached"
        assert "cache-control" not in dict(service._options.headers)

def test_with_min_fresh():
    import httpx
    with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, json=dict(request.headers)))) as client:
        service = ServiceHttp('https://example.test', client=client)
        assert service.with_min_fresh(30).get('/').json()["cache-control"] == "min-fresh=30"
        assert "cache-control" not in dict(service._options.headers)

def test_with_max_stale():
    import httpx
    with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, json=dict(request.headers)))) as client:
        service = ServiceHttp('https://example.test', client=client)
        assert service.with_max_stale(60).get('/').json()["cache-control"] == "max-stale=60"
        assert "cache-control" not in dict(service._options.headers)

def test_with_if_range():
    import httpx
    with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, json=dict(request.headers)))) as client:
        service = ServiceHttp('https://example.test', client=client)
        assert service.with_if_range('"abc"').get('/').json()["if-range"] == "\"abc\""
        assert "if-range" not in dict(service._options.headers)

def test_accept_html():
    import httpx
    with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, json=dict(request.headers)))) as client:
        service = ServiceHttp('https://example.test', client=client)
        assert service.accept_html().get('/').json()["accept"] == "text/html"
        assert "accept" not in dict(service._options.headers)

def test_accept_ndjson():
    import httpx
    with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, json=dict(request.headers)))) as client:
        service = ServiceHttp('https://example.test', client=client)
        assert service.accept_ndjson().get('/').json()["accept"] == "application/x-ndjson"
        assert "accept" not in dict(service._options.headers)

def test_as_octet_stream():
    import httpx
    with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, json=dict(request.headers)))) as client:
        service = ServiceHttp('https://example.test', client=client)
        assert service.as_octet_stream().get('/').json()["content-type"] == "application/octet-stream"
        assert "content-type" not in dict(service._options.headers)

def test_as_text():
    import httpx
    with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, json=dict(request.headers)))) as client:
        service = ServiceHttp('https://example.test', client=client)
        assert service.as_text().get('/').json()["content-type"] == "text/plain"
        assert "content-type" not in dict(service._options.headers)

