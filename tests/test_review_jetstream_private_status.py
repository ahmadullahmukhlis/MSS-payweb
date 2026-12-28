from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.jetstream import ActiveTeams,active_team_router

def test_private_status(monkeypatch):
    class Auth:
        db=None
        def current_user(self):return {"id":1}
    monkeypatch.setattr(ActiveTeams,"selection_status",lambda self,uid:{"team":None,"selected_id":None,"stale":False})
    app=FastAPI()
    app.include_router(active_team_router(Auth()))
    response=TestClient(app).get("/account/active-team/status")
    assert response.status_code==200
    assert {part.strip().lower() for part in response.headers["cache-control"].split(",")}=={"private","no-store"}
    assert response.json()=={"team":None,"selected_id":None,"stale":False}
