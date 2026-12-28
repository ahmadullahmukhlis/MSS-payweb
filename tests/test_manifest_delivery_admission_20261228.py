import pytest
from itertools import repeat
from pyweb import frontend_asset_manifest_validation as m
def manifest():return {"a":{"file":"a.js","imports":["b"],"dynamicImports":["c"]},"b":{"file":"b.js"},"c":{"file":"c.js"}}

def test_entry_inventory_preflight():
    for entries in (None,{"a":1},repeat("a")):
        with pytest.raises(ValueError):m.asset_delivery_changes(manifest(),manifest(),entries)

def test_shared_files_count_distinct_entries():
    assert m.asset_shared_files(manifest(),["a","a"])==()
    assert m.asset_shared_files(manifest(),["a","b"])==("b.js",)

def test_size_callbacks_cannot_change_report_inventory():
    data=manifest()
    def size(path):
        data["a"]["imports"]=[]
        return 2
    result=m.asset_delivery_report(data,"a",size)
    assert result["initial"]==("a.js","b.js") and result["lazy"]==("c.js",)
    assert result["initial_bytes"]==4 and result["total_bytes"]==6

def test_preload_policy_validates_empty_inventory():
    with pytest.raises(TypeError):m.asset_preload_budget({"a":{"file":"a.js"}},"a",None,maximum=0)
    data={"a":{"file":"a.js","imports":["b"]},"b":{"file":"a.js"}}
    assert m.asset_preload_budget(data,"a",lambda _:pytest.fail("duplicate"),maximum=10)=={"files":(),"bytes":0}

def test_release_compatibility():
    previous=manifest()
    current={"a":{"file":"new.js"}}
    assert m.asset_release_compatibility(previous,current,["a","b"])=={"removed":("b",),"changed":{"a":{"previous":"a.js","current":"new.js"}}}
