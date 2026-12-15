from types import SimpleNamespace
from unittest.mock import Mock
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.agent_kit import agent_kit_router

def test_reverse_pagination_passes_owner(monkeypatch):
    page=Mock(return_value={"runs":[],"next_after":None})
    monkeypatch.setattr("pyweb.agent_kit.run_page",page)
    app=FastAPI()
    app.include_router(agent_kit_router(SimpleNamespace(current_user=lambda:{"id":3}),None,None,lambda u:True))
    with TestClient(app) as client:
        assert client.get("/agent-kit/runs?descending=true").status_code==200
        page.assert_called_once_with(None,"3",after=None,limit=50,state=None,descending=True)
