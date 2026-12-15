from types import SimpleNamespace
from unittest.mock import Mock
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.agent_kit import agent_kit_router

def test_summary_uses_authenticated_owner(monkeypatch):
    counts=Mock(return_value={"pending":2})
    monkeypatch.setattr("pyweb.agent_kit.run_counts",counts)
    app=FastAPI()
    app.include_router(agent_kit_router(SimpleNamespace(current_user=lambda:{"id":8}),None,None,lambda u:True))
    with TestClient(app) as client:
        result=client.get("/agent-kit/runs/summary")
        assert result.status_code==200
        assert result.json()=={"counts":{"pending":2}}
        assert result.headers["cache-control"]=="no-store"
    counts.assert_called_once_with(None,"8")
