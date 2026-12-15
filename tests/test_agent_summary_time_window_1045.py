from types import SimpleNamespace
from unittest.mock import Mock
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.agent_kit import agent_kit_router

def test_summary_window_is_owner_scoped(monkeypatch):
    counts=Mock(return_value={"pending":2})
    monkeypatch.setattr("pyweb.agent_kit.run_counts",counts)
    app=FastAPI()
    app.include_router(agent_kit_router(SimpleNamespace(current_user=lambda:{"id":7}),None,None,lambda u:True))
    with TestClient(app) as c:
        assert c.get("/agent-kit/runs/summary?updated_since=10&updated_before=20").json()=={"counts":{"pending":2}}
        counts.assert_called_once_with(None,"7",updated_since=10,updated_before=20)
        assert c.get("/agent-kit/runs/summary?updated_since=20&updated_before=10").status_code==422
    assert counts.call_count==1
