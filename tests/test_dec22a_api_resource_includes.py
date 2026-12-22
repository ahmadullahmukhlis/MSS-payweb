import pytest
from pyweb.api_resource_includes import *
L={"team":lambda r:{"id":2},"team.owner":lambda r:{"id":3}}
def allow(*_):return True
def test_registry():
    with pytest.raises(ValueError):include_loader_registry({"a.b":lambda _:None})
def test_expanded():assert include_expanded_paths("team.owner",L)==("team","team.owner")
def test_authorized():
    with pytest.raises(PermissionError):include_authorized_paths("team.owner",L,actor=1,authorize=lambda a,p:p!="team")
def test_load():assert include_load_value(lambda _:None,{}) is None
def test_resolve():assert include_resolve({},"team.owner",L,actor=1,authorize=allow)=={"team":{"id":2,"owner":{"id":3}}}
def test_batch():assert include_resolve_batch([{}],"team",L,actor=1,authorize=allow)==({"team":{"id":2}},)
def test_report():assert include_registry_report(L)["depth"]==2
def test_plan():assert include_plan_authorized("team.owner",L,actor=1,authorize=allow)["tree"]=={"team":{"owner":{}}}
def test_resolver():assert include_resolver(L,allow)(1,{},"team")=={"team":{"id":2}}
def test_response():assert include_response({},"team",L,actor=1,authorize=allow).headers["cache-control"]=="no-store"
