import pytest
from pyweb.http_service_fake_transport import HttpFake

def test_fake():
    with HttpFake("https://example.org") as fake:
        fake.respond("GET","/health",503)
        fake.respond("GET","/health",json={"ok":True})
        assert fake.service.retry(2,delay=0).get("/health").json()=={"ok":True}
        assert len(fake.requests)==2
        fake.assert_consumed()
        with pytest.raises(AssertionError):fake.service.get("/unexpected")
