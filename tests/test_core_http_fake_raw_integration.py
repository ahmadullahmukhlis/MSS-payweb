import httpx
import pytest
from pyweb.http_service_fake_transport import HttpFake


def test_raw_fixture_default_transport():
    with HttpFake("https://example.com") as fake:
        fake.respond_raw("GET","/x",content=b"hello",headers={"X-Test":"yes"})
        response=fake.service.get("/x")
        assert response.content==b"hello"
        assert response.headers["X-Test"]=="yes"
        fake.assert_consumed()


def test_mixed_queue():
    with HttpFake("https://example.com") as fake:
        fake.respond("GET","/x",json={"a":1})
        fake.respond_raw("GET","/x",content=b"raw")
        assert fake.service.get("/x").json()=={"a":1}
        assert fake.service.get("/x").content==b"raw"


def test_error_advances_queue():
    with HttpFake("https://example.com") as fake:
        fake.respond_error("GET","/x",httpx.ConnectError("offline"))
        fake.respond_raw("GET","/x",content=b"next")
        service=fake.service.without_retry()
        with pytest.raises(httpx.ConnectError):
            service.get("/x")
        assert service.get("/x").content==b"next"


def test_clear_removes_raw_metadata():
    with HttpFake("https://example.com") as fake:
        fake.respond_raw("GET","/x",content=b"old")
        assert fake.clear_responses()==1
        fake.respond("GET","/x",json={"new":True})
        assert fake.service.get("/x").json()=={"new":True}


def test_invalid_status_rejected():
    with HttpFake("https://example.com") as fake:
        with pytest.raises(ValueError):
            fake.respond("GET","/x",status=999)
        assert fake.pending_count()==0
