from fastapi import FastAPI,Request
from fastapi.testclient import TestClient
from pyweb.core import Router

def test_any_registers_supported_methods():
    router=Router()
    @router.any("/endpoint")
    def endpoint(request:Request):return {"method":request.method}
    app=FastAPI();app.include_router(router)
    with TestClient(app) as c:
        for method in ("GET","POST","PUT","PATCH","DELETE","OPTIONS"):
            assert c.request(method,"/endpoint").json()=={"method":method}
        assert c.head("/endpoint").status_code==200
        assert c.request("TRACE","/endpoint").status_code==405
