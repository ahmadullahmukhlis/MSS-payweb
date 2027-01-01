import pytest
from pyweb.services import Gate, HTTPException

def test_authorize_resources():
    gate = Gate()
    gate.define("read", lambda user, resource: resource <= user)
    assert gate.authorize_resources("read", 2, [1, 2]) == (1, 2)
    with pytest.raises(HTTPException) as error:
        gate.authorize_resources("read", 2, [1, 3])
    assert error.value.status_code == 403
    with pytest.raises(ValueError):
        gate.authorize_resources("read", 2, [])
