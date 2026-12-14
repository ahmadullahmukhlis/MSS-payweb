import httpx
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.scout import MeiliEngine
from pyweb.scout_status_api import status_router

class Engine(MeiliEngine):
    def __init__(self,error):self.index="orders";self.fields={"id"};self.error=error
    def _call(self,*args,**kwargs):raise self.error

def test_management_errors_are_safe_and_consistent():
    for error,status in [(httpx.ReadTimeout("private"),504),(httpx.ConnectError("private"),502),(ValueError("private"),502)]:
        app=FastAPI()
        app.include_router(status_router(Engine(error),lambda:1,lambda *a:True))
        with TestClient(app) as c:
            for path in ("/search/admin/health","/search/admin/tasks/1"):
                response=c.get(path)
                assert response.status_code==status and "private" not in response.json()["detail"]
                assert response.headers["cache-control"]=="private, no-store"
