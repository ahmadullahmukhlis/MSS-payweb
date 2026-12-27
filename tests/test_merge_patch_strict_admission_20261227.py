import pytest
from fastapi import Depends,FastAPI
from fastapi.testclient import TestClient
from pyweb import api_json_merge_patch as m

@pytest.mark.parametrize("value",[{1:"x"},(1,2),{"x":"\ud800"},{"x":float("inf")}])
def test_invalid_programmatic_json(value):
    with pytest.raises(ValueError):m.merge_patch({},value)

def test_depth_of_array_payload():
    value=0
    for _ in range(70):value=[value]
    with pytest.raises(ValueError):m.merge_patch({},value)

def test_changed_path_budget_on_wide_dictionary():
    with pytest.raises(ValueError):m.changed_paths({}, {str(i):i for i in range(10001)})

def test_array_type_changes_are_visible():
    assert m.changed_paths({"a":[{"x":True}]},{"a":[{"x":1}]}) == (("a",),)

def test_policy_is_deterministic():
    seen=[]
    assert m.authorized_merge({},{"z":1,"a":2},"actor",lambda actor,path:seen.append(path) or True)=={"z":1,"a":2}
    assert seen==[("a",),("z",)]
    with pytest.raises(PermissionError):m.authorized_merge({},{},"actor",None)

def test_bad_configuration():
    for options in ({"maximum":0},{"max_messages":0},{"timeout":0},{"max_depth":-1}):
        with pytest.raises(ValueError):m.merge_patch_dependency(**options)

def test_strict_http_admission():
    app=FastAPI()
    @app.patch("/")
    async def endpoint(value=Depends(m.merge_patch_dependency(maximum=128,max_depth=4))):
        return value
    client=TestClient(app)
    headers={"content-type":"application/merge-patch+json"}
    assert client.patch("/",content='{"a":null}',headers=headers).json()=={"a":None}
    for body in ('{"a":1,"a":2}','{"a":1e999}','{"a":[[[[[0]]]]]}'):
        response=client.patch("/",content=body,headers=headers)
        assert response.status_code==400 and response.headers["cache-control"]=="no-store"
    response=client.patch("/",content='{}',headers={**headers,"content-encoding":"gzip"})
    assert response.status_code==415
    assert client.patch("/",content='{}',headers={"content-type":"application/json"}).status_code==415
