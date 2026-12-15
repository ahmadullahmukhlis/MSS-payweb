from unittest.mock import Mock
from pyweb.security import Sessions
from starlette.responses import Response
def test_logout_invalid_cookie_skips_database():
    database=Mock()
    sessions=Sessions(database)
    response=Response()
    request=Mock()
    request.cookies={"pyweb_session":"malformed"}
    sessions.revoke(request,response)
    database.transaction.assert_not_called()
    assert "pyweb_session=" in response.headers["set-cookie"]
