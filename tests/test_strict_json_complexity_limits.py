import pytest
from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.http_json_body_strict import decode_strict_json,strict_json_dependency

@pytest.mark.parametrize("body",[b'{"\\ud800":1}',b'{"x":"\\udfff"}',b'["\\ud800"]'])
def test_surrogates_rejected(body):
    with pytest.raises(ValueError):decode_strict_json(body)

def test_valid_surrogate_pair():
    assert decode_strict_json(b'"\\ud83d\\ude00"')=="\U0001f600"

def test_depth_and_node_budgets():
    assert decode_strict_json(b'{"x":[1]}',max_depth=2,max_nodes=4)=={"x":[1]}
    with pytest.raises(ValueError):decode_strict_json(b'{"x":[1]}',max_depth=1)
    with pytest.raises(ValueError):decode_strict_json(b'{"x":[1]}',max_nodes=3)
    assert decode_strict_json(b'null',max_depth=0,max_nodes=1) is None

@pytest.mark.parametrize("options",[{"max_depth":True},{"max_depth":129},{"max_nodes":0}])
def test_invalid_policy(options):
    with pytest.raises(ValueError):strict_json_dependency(**options)

def test_dependency_complexity_and_immutable_fields():
    required=["x"];allowed=["x"]
    dependency=strict_json_dependency(required=required,allowed=allowed,max_nodes=4)
    required.clear();allowed.append("z")
    app=FastAPI()
    @app.post("/")
    def endpoint(body=Depends(dependency)):return body
    client=TestClient(app)
    assert client.post("/",json={"x":[1]}).status_code==200
    for body,status in (({"x":[1,2]},400),({},422),({"z":1},422)):
        response=client.post("/",json=body)
        assert response.status_code==status
        assert response.headers["cache-control"]=="no-store"
