
import pytest
from pyweb.fluent import Fluent

def test_fluent_batch():
    f=Fluent({"a":1,"b":2,"c":{"x":3}})
    assert f.with_values({"a":5}).get("a")==5
    assert f.require_type("a",int)==1
    assert f.require_path("c.x")==3
    assert f.update_many({"a":lambda n:n+1,"b":lambda n:n*2}).all()=={"a":2,"b":4,"c":{"x":3}}
    assert f.only("a","b").map_items(lambda k,v:(k.upper(),v*2)).all()=={"A":2,"B":4}
    assert f.rename_many({"a":"b","b":"a"}).get("a")==2
    assert f.group_by(lambda k,v:type(v).__name__)["int"].all()=={"a":1,"b":2}
    assert f.reject(lambda k,v:k=="c").all()=={"a":1,"b":2}
    assert f.only("a","b").reduce(lambda acc,k,v:acc+v,0)==3
    assert f.compare_and_set("a",1,9).get("a")==9
    assert f.get("a")==1
    with pytest.raises(ValueError):
        f.rename_many({"a":"b"})
    with pytest.raises(ValueError):
        f.compare_and_set("a",True,9,strict=True)


def test_compare_and_set_compatibility():
    f=Fluent({"a":1})
    assert f.compare_and_set("a",True,9) is None
    assert f.compare_and_set("missing",1,9) is None
