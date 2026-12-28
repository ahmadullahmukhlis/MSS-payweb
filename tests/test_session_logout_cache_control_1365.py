from unittest.mock import Mock
from starlette.responses import Response
from starlette.requests import Request
from pyweb.security import Sessions

def test_logout_always_disables_response_caching():
    db=Mock()
    sessions=Sessions(db)
    request=Request({"type":"http","method":"POST","path":"/logout","headers":[]})
    response=Response()
    sessions.revoke(request,response)
    assert response.headers["cache-control"]=="no-store"
    assert "Max-Age=0" in response.headers["set-cookie"]
    db.transaction.assert_not_called()
