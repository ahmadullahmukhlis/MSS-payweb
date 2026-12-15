from types import SimpleNamespace
from unittest.mock import Mock
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.agent_kit import agent_kit_router

def test_summary_zero_fill_is_optional(monkeypatch):
    counts=Mock(return_value={"pending":3})
    monkeypatch.setattr("pyweb.agent_kit.run_counts",counts)
    app=FastAPI()
    app.include_router(agent_kit_router(SimpleNamespace(current_user=lambda:{"id":7}),None,None,lambda u:True))
    with TestClient(app) as c:
        assert c.get("/agent-kit/runs/summary").json()=={"counts":{"pending":3}}
        r=c.get("/agent-kit/runs/summary?include_empty=true")
        assert r.json()=={"counts":{"pending":3,"running":0,"completed":0,"failed":0}}
        assert r.headers["cache-control"]=="no-store"
    assert all(call.args==(None,"7") for call in counts.call_args_list)
