
import hashlib
import httpx
import pytest
from pyweb.http_client import ServiceHttp

def test_checked_requests():
    def respond(request):
        return httpx.Response(400 if request.url.path=="/bad" else 204)
    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        http=ServiceHttp("https://example.test",client=client)
        for method in (http.post_checked,http.put_checked,http.patch_checked,http.delete_checked,http.head_checked,http.options_checked):
            assert method("/ok").status_code==204
            with pytest.raises(httpx.HTTPStatusError):
                method("/bad")
        assert http.request_checked("GET","/ok").status_code==204

def test_typed_downloads(monkeypatch):
    with httpx.Client() as client:
        http=ServiceHttp("https://example.test",client=client)
        monkeypatch.setattr(http,"get_json",lambda *a,**k:{"ok":True})
        assert http.get_object("/test")=={"ok":True}
        with pytest.raises(ValueError):
            http.get_array("/test")
        monkeypatch.setattr(http,"get_json",lambda *a,**k:[1])
        assert http.get_array("/test")==[1]
        monkeypatch.setattr(http,"get_bytes",lambda *a,**k:b"abc")
        assert http.get_verified("/test",hashlib.sha256(b"abc").hexdigest())==b"abc"
        with pytest.raises(ValueError):
            http.get_verified("/test","0"*64)
