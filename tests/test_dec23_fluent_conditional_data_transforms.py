import pytest
from pyweb.fluent import Fluent

def test_fluent_mutations():
    f=Fluent({"nested":{"count":2},"flag":False,"name":"sample"})
    assert f.with_path("nested.count",3).require_path("nested.count")==3
    assert not f.without_path("nested.count").has_path("nested.count")
    assert f.require_path("nested.count")==2
    assert f.update_path("nested.count",lambda n:n+1).require_path("nested.count")==3
    assert f.compare_and_set("flag",0,True) is None
    assert f.compare_and_set("flag",False,True).get("flag") is True
    value,remaining=f.pop("name")
    assert value=="sample" and not remaining.has("name")
    assert f.only("name").map_entries(lambda k,v:(k.upper(),v.upper())).all()=={"NAME":"SAMPLE"}
    assert f.require_types({"flag":bool}) is f
    assert f.reject_unknown("nested","flag","name") is f
    assert f.map_selected({"name":str.upper}).get("name")=="SAMPLE"
    assert f.get("name")=="sample"
    with pytest.raises(TypeError): f.require_types({"flag":int})
    with pytest.raises(ValueError): f.reject_unknown("name")
    with pytest.raises(ValueError): f.map_entries(lambda k,v:("same",v))
