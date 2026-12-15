from types import SimpleNamespace
from unittest.mock import Mock
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.agent_kit import agent_kit_router

def test_updated_since_is_owner_scoped(monkeypatch):
    page=Mock(return_value={"runs":[],"next_after":None})
    monkeypatch.setattr("pyweb.agent_kit.run_page",page)
    auth=SimpleNamespace(current_user=lambda:{"id":17})
    app=FastAPI()
    app.include_router(agent_kit_router(auth,None,None,lambda u:True))
    with TestClient(app) as client:
        result=client.get("/agent-kit/runs",params={"updated_since":100})
        assert result.status_code==200
        assert result.headers["cache-control"]=="no-store"
        page.assert_called_once_with(None,"17",after=None,limit=50,state=None,updated_since=100)
        assert client.get("/agent-kit/runs",params={"updated_since":-1}).status_code==422
