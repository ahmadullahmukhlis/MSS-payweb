from starlette.requests import Request
from unittest.mock import Mock
from fastapi import HTTPException
import pytest
from pyweb.security import Sessions

@pytest.mark.parametrize("value",["bad","x"*44,"!"*43])
def test_invalid_cookie_never_queries_database(value):
    db=Mock()
    sessions=Sessions(db)
    with pytest.raises(HTTPException) as exc:
        sessions.current(Request({'type':'http','method':'GET','path':'/','headers':[(b'cookie',f'{sessions.cookie}={value}'.encode())]}))
    assert exc.value.status_code==401
    db.transaction.assert_not_called()
