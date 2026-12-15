from fastapi import FastAPI,Response
from fastapi.testclient import TestClient
from pyweb.core import Router

def test_route_helpers():
    router=Router()
    @router.head("/health")
    def health():return Response(status_code=204)
    router.options("/health",lambda:Response(status_code=204,headers={"Allow":"HEAD, OPTIONS"}))
    app=FastAPI();app.include_router(router)
    with TestClient(app) as client:
        assert client.head("/health").status_code==204
        assert client.options("/health").headers["Allow"]=="HEAD, OPTIONS"
