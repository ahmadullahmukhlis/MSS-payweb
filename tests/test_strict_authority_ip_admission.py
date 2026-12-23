import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.http_trusted_host_guard import host_authority_header, StrictAuthorityGuard


def app_client(**options):
    app=FastAPI()
    @app.get("/")
    def root():
        return {"ok":True}
    app.add_middleware(StrictAuthorityGuard,**options)
    return TestClient(app,base_url="https://example.test")


def test_duplicate_after_previous_header_limit():
    headers=[(b"host",b"example.test")]+[(b"x-test",b"x")]*100+[(b"host",b"other.test")]
    with pytest.raises(ValueError):
        host_authority_header(headers)


def test_excess_header_budget():
    with pytest.raises(ValueError):
        host_authority_header([(b"host",b"example.test")]+[(b"x",b"y")]*1000)


def test_malformed_header():
    with pytest.raises(ValueError):
        host_authority_header([(b"host",b"example.test"),None])


def test_dns_and_case():
    client=app_client(hosts=["example.test"],ports=[443])
    assert client.get("/",headers={"Host":"EXAMPLE.TEST"}).status_code==200


def test_port_denial():
    client=app_client(hosts=["example.test"],ports=[443])
    response=client.get("/",headers={"Host":"example.test:8443"})
    assert response.status_code==400
    assert response.headers["cache-control"]=="no-store"


def test_ipv6_explicit_allowlist():
    client=app_client(hosts=[],ip_addresses=["2001:db8::1"],ports=[443])
    assert client.get("/",headers={"Host":"[2001:db8::1]"}).status_code==200
    assert client.get("/",headers={"Host":"[2001:db8::2]"}).status_code==400


def test_ipv6_invalid_authorities():
    client=app_client(hosts=[],ip_addresses=["::1"],ports=[443])
    for host in ("[::1","[::1]extra","[::1]:0","[::1%eth0]"):
        assert client.get("/",headers={"Host":host}).status_code==400


def test_ipv4_explicit_allowlist():
    client=app_client(hosts=[],ip_addresses=["192.0.2.1"],ports=[443])
    assert client.get("/",headers={"Host":"192.0.2.1"}).status_code==200
    assert client.get("/",headers={"Host":"192.0.2.2"}).status_code==400


def test_wildcard_dns_boundary():
    client=app_client(hosts=["*.example.test"],ports=[443])
    assert client.get("/",headers={"Host":"a.example.test"}).status_code==200
    assert client.get("/",headers={"Host":"example.test"}).status_code==400


def test_duplicate_host():
    client=app_client(hosts=["example.test"],ports=[443])
    assert client.get("/",headers=[("Host","example.test"),("Host","evil.test")]).status_code==400
