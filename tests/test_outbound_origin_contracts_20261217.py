import pytest
from pyweb import http_client_origin_policy as m
def policy():return m.OriginPolicy(["https://example.com","https://api.example.com:8443"])
class Client:
    def request(self,method,url,**kw):return method,url,kw

def test_format_origin():
    assert m.OriginPolicy.format_origin(("https","::1",443))=="https://[::1]"

def test_allowed_origins():
    assert policy().allowed_origins()==("https://api.example.com:8443","https://example.com")

def test_permits():
    assert not policy().permits("https://example.com.evil.invalid")

def test_require_all():
    with pytest.raises(PermissionError):
        policy().require_all(["https://example.com","https://other.invalid"])

def test_restrict():
    with pytest.raises(PermissionError):
        policy().restrict(["https://other.invalid"])

def test_same_origin():
    assert policy().same_origin("https://example.com/a","https://example.com/b")

def test_origin_report():
    assert policy().origin_report("https://other.invalid")["allowed"] is False

def test_prepare_request():
    with pytest.raises(ValueError):
        policy().prepare_request("GET","https://example.com",headers={"Host":"other.invalid"})

def test_request_checked():
    assert policy().request_checked(Client(),"GET","https://example.com")[2]["follow_redirects"] is False

def test_request_many():
    assert len(policy().request_many(Client(),[{"method":"GET","url":"https://example.com"}]))==1
