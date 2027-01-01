import pytest
from pyweb.services import Gate, HTTPException

def test_execute_authorized_all():
    gate = Gate()
    gate.define("read", lambda user: True)
    gate.define("write", lambda user: user == "admin")
    seen = []
    with pytest.raises(HTTPException):
        gate.execute_authorized_all(["read", "write"], "guest", lambda: seen.append(1))
    assert seen == []
    assert gate.execute_authorized_all(["read", "write"], "admin", lambda: 42) == 42
