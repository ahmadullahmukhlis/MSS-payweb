from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.responses import PlainTextResponse
from pyweb.security_protected_response_header_stripping import ServerHeaderPolicy
def test_policy():
    app=FastAPI()
    app.add_middleware(ServerHeaderPolicy)
    @app.get("/")
    def index():return PlainTextResponse("ok",headers={"Server":"internal","X-Powered-By":"private","X-Request-ID":"123"})
    result=TestClient(app).get("/")
    assert "server" not in result.headers
    assert "x-powered-by" not in result.headers
    assert result.headers["x-request-id"]=="123"
