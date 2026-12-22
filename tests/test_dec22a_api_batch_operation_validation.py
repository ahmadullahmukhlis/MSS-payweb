import pytest
from contextlib import nullcontext
from pyweb.api_batch_operation_validation import *
class DB:
    def transaction(self):return nullcontext(1)
def contract():return batch_contract({"a":lambda s,u,d:d["x"]},{"a":lambda d:{"x":int(d["x"])}},{"a":1})
R=[{"id":"one","action":"a","data":{"x":"1"}}]
def allow(*_):return True
def test_contract():
    with pytest.raises(ValueError):batch_contract({}, {}, {})
def test_prepare():assert batch_contract_prepare(R,contract())[0]["data"]=={"x":1}
def test_auth():
    with pytest.raises(PermissionError):batch_contract_authorize(R,contract(),1,lambda *_:False)
def test_digest():assert len(batch_contract_digest(R,contract()))==64
def test_preview():assert batch_contract_preview(R,contract(),1,allow)["count"]==1
def test_execute():assert batch_contract_execute(DB(),R,contract(),1,allow)==({"id":"one","result":1},)
def test_confirmed():
    with pytest.raises(ValueError):batch_contract_confirmed(DB(),R,contract(),1,allow,"0"*64)
def test_response():assert batch_contract_response([]).headers["cache-control"]=="no-store"
def test_endpoint():
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    app=FastAPI();app.add_api_route("/batch",batch_contract_endpoint(DB(),contract(),allow,lambda:1),methods=["POST"])
    assert TestClient(app).post("/batch",json=R).json()=={"results":[{"id":"one","result":1}]}
def test_install():
    from fastapi import FastAPI
    app=FastAPI();batch_contract_install(app,"/batch",DB(),contract(),allow,lambda:1)
    with pytest.raises(ValueError):batch_contract_install(app,"/batch",DB(),contract(),allow,lambda:1)
