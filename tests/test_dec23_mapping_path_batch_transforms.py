import pytest
from pyweb import support_mapping_path_mutation as p

def test_nested_mapping_operations():
    data={"a":{"n":1,"flag":False,"items":[1]}}
    assert p.path_set_many(data,{"a.n":2,"b":3})["a"]["n"]==2
    assert p.path_require_many(data,["a.n","a.flag"])=={"a.n":1,"a.flag":False}
    assert p.path_copy(data,"a.n","b")["b"]==1
    assert p.path_compare_and_set(data,"a.n",True,3) is None
    assert p.path_compare_and_set(data,"a.n",1,3)["a"]["n"]==3
    assert p.path_pop(data,"a.n")[0]==1
    assert not p.path_exists(p.path_pop(data,"a.n")[1],"a.n")
    assert p.path_append(data,"a.items",2)["a"]["items"]==[1,2]
    assert p.path_increment(data,"a.n",2)["a"]["n"]==3
    assert p.path_toggle(data,"a.flag")["a"]["flag"] is True
    assert p.path_merge(data,"a",{"extra":4})["a"]["extra"]==4
    assert p.path_missing(data,["a.n","b","b"])==("b",)
    assert data=={"a":{"n":1,"flag":False,"items":[1]}}
    with pytest.raises(ValueError): p.path_append(data,"a.items",2,maximum=1)
    with pytest.raises(ValueError): p.path_copy(data,"a.n","a.flag")
