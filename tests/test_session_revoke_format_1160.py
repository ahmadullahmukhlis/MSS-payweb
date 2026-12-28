from unittest.mock import Mock
import pytest
from fastapi import HTTPException
from pyweb.security import Sessions
from starlette.requests import Request
from starlette.responses import Response

def test_logout_invalid_cookie_skips_database():
    database=Mock()
    sessions=Sessions(database)
    response=Response()
    request=Request({"type":"http","method":"POST","path":"/logout","headers":[(b"cookie",b"pyweb_session=malformed")]})
    with pytest.raises(HTTPException) as error:
        sessions.revoke(request,response)
    assert error.value.status_code==401
    database.transaction.assert_not_called()

def test_logout_without_cookie_clears_browser_cookie():
    database=Mock()
    response=Response()
    Sessions(database).revoke(Request({"type":"http","method":"POST","path":"/logout","headers":[]}),response)
    database.transaction.assert_not_called()
    assert "pyweb_session=" in response.headers["set-cookie"]
    assert response.headers["cache-control"]=="no-store"
