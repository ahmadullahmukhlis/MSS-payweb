import pytest
from pyweb.http_response_body_policy import allows_response_body

def test_body_policy():
    assert allows_response_body("GET",200)
    assert not allows_response_body("HEAD",200)
    assert all(not allows_response_body("GET",status) for status in (100,101,204,205,304))
    assert not allows_response_body("CONNECT",200)
    assert allows_response_body("GET",404)
    with pytest.raises(ValueError): allows_response_body("GET",99)
