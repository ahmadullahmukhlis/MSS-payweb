import pytest
from fastapi import FastAPI,Request
from fastapi.testclient import TestClient
from pyweb.core import Router

def test_match_registers_selected_methods():
    r=Router()
    @r.match(["get","post"],"/items")
    def items(request:Request):return {"method":request.method}
    app=FastAPI();app.include_router(r)
    with TestClient(app) as c:
        assert c.get("/items").json()=={"method":"GET"}
        assert c.post("/items").json()=={"method":"POST"}
        assert c.put("/items").status_code==405
    for bad in ([],["GET","get"],["TRACE"],"GET"):
        with pytest.raises(ValueError):r.match(bad,"/invalid")
