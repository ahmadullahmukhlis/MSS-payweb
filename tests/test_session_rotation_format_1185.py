from unittest.mock import Mock
from starlette.responses import Response
from pyweb.security import Sessions

def test_malformed_previous_session_is_not_queried():
    sessions=Sessions(None)
    session=Mock()
    response=Response()
    csrf=sessions.create(session,1,response,previous="invalid")
    assert len(csrf)==43
    session.execute.assert_not_called()
    session.add.assert_called_once()
    assert "pyweb_session=" in response.headers["set-cookie"]
