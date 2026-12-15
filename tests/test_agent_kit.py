from fastapi import FastAPI, Header
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.persistent_agent_runs import AgentRun, AgentRuns
from pyweb.agent_kit import agent_kit_router

def test_run_creation_and_owner_boundary(tmp_path):
    db = Database('sqlite:///' + str(tmp_path / 'runs.db'))
    AgentRun.__table__.create(db.engine)
    class Auth:
        def current_user(self, x_account: int = Header()):
            return {'id': x_account}
    class Registry:
        def run(self, principal, question):
            return str(principal['id']) + ':' + question
    app = FastAPI()
    app.include_router(agent_kit_router(Auth(), Registry(), AgentRuns(db),
                                         lambda user: user['id'] != 3))
    try:
        with TestClient(app) as client:
            first, second = {'X-Account':'1'}, {'X-Account':'2'}
            result = client.post('/agent-kit/runs', headers=first, json={'question':'hello'})
            assert result.status_code == 201
            path = '/agent-kit/runs/' + result.json()['id']
            assert client.get(path, headers=first).json()['output'] == {'answer':'1:hello'}
            assert client.get(path, headers=second).status_code == 404
            assert client.get(path, headers=first).headers['cache-control'] == 'no-store'
            assert client.post('/agent-kit/runs', headers={'X-Account':'3'}, json={'question':'hello'}).status_code == 429
    finally:
        db.engine.dispose()


def test_run_management_preserves_owner_and_lifecycle(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"management.db"))
    AgentRun.__table__.create(db.engine)
    runs=AgentRuns(db)
    class Auth:
        def current_user(self,x_account:int=Header()):
            return {"id":x_account}
    app=FastAPI()
    app.include_router(agent_kit_router(Auth(),object(),runs,lambda user:True))
    try:
        pending=runs.start("1")
        foreign=runs.start("2")
        active=runs.start("1")
        assert runs.claim("1",active)
        with TestClient(app) as client:
            h={"X-Account":"1"}
            result=client.get("/agent-kit/runs",headers=h,params={"state":"pending"})
            assert result.status_code==200
            assert result.headers["cache-control"]=="no-store"
            assert [r["id"] for r in result.json()["runs"]]==[pending]
            assert client.post(f"/agent-kit/runs/{foreign}/cancel",headers=h).status_code==404
            assert client.delete(f"/agent-kit/runs/{foreign}",headers=h).status_code==404
            assert client.delete(f"/agent-kit/runs/{pending}",headers=h).status_code==409
            assert client.post(f"/agent-kit/runs/{active}/cancel",headers=h).status_code==409
            assert client.post(f"/agent-kit/runs/{pending}/cancel",headers=h).json()["state"]=="failed"
            assert not runs.claim("1",pending)
            assert client.delete(f"/agent-kit/runs/{pending}",headers=h).status_code==204
            assert client.get(f"/agent-kit/runs/{pending}",headers=h).status_code==404
            assert runs.get("2",foreign)["state"]=="pending"
    finally:db.engine.dispose()
