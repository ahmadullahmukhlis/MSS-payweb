from pyweb.http_client import ServiceHttp

def test_accept_text_preserves_parent():
    with ServiceHttp("https://example.com") as service:
        json_service=service.accept_json()
        text_service=json_service.accept_text()
        assert dict(text_service._options.headers)["accept"]=="text/plain"
        assert dict(json_service._options.headers)["accept"]=="application/json"
        assert text_service.client is service.client
