import pytest
from pyweb.services import Gate, HTTPException

def test_execute_authorized_any():
    gate = Gate()
    gate.define("read", lambda user: user == "reader")
    gate.define("write", lambda user: user == "writer")
    seen = []
    with pytest.raises(HTTPException):
        gate.execute_authorized_any(["read", "write"], "guest", lambda: seen.append(1))
    assert seen == []
    assert gate.execute_authorized_any(["read", "write"], "reader", lambda: 42) == 42
