import pytest
from starlette.responses import Response
from pyweb.http_response_vary_policy import vary

def test_vary():
    response=Response(headers={"Vary":"Accept-Encoding"})
    vary(response,"accept-encoding","Accept-Language")
    assert response.headers["vary"]=="Accept-Encoding, Accept-Language"
    with pytest.raises(ValueError):vary(response,"bad field")
