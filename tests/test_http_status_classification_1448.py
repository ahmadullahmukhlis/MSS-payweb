import pytest
from pyweb.http_status_classification import status_class,status_phrase
def test_status():
    assert status_class(101)=="informational"
    assert status_class(201)=="success"
    assert status_class(302)=="redirection"
    assert status_class(404)=="client_error"
    assert status_class(503)=="server_error"
    assert status_phrase(200)=="OK"
    assert status_phrase(599) is None
    with pytest.raises(ValueError): status_class(True)
