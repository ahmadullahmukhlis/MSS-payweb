from types import SimpleNamespace
from starlette.responses import Response
from pyweb.security import Sessions


def test_session_rotation_closes_revocation_before_issuing_credentials():
    class Result:
        closed=False
        def close(self):self.closed=True
    class Session:
        def execute(self,statement):
            self.result=Result()
            return self.result
        def add(self,row):
            assert self.result.closed
            self.row=row
    session=Session()
    owner=SimpleNamespace(ttl=60,remember_ttl=600,cookie="session",secure=True)
    response=Response()
    csrf=Sessions.create(owner,session,7,response,previous="a"*43)
    assert session.result.closed
    assert session.row.user_id==7
    assert len(csrf)==43
    assert response.headers["cache-control"]=="no-store"
    assert "HttpOnly" in response.headers["set-cookie"]
