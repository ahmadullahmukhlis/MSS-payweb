import pytest
from pyweb.frontend_asset_manifest_validation import *
M={"a":{"file":"a.js","imports":["b"],"dynamicImports":["c"]},"b":{"file":"b.js"},"c":{"file":"c.js"}}
def test_sizes():assert asset_size_inventory(M,["a"],lambda p:2)=={"a.js":2,"b.js":2,"c.js":2}
def test_initial():assert asset_initial_inventory(M,"a")==("a.js","b.js")
def test_lazy():assert asset_lazy_inventory(M,"a")==("c.js",)
def test_report():assert asset_delivery_report(M,"a",lambda p:3)["initial_bytes"]==6
def test_budget():
    with pytest.raises(ValueError):asset_require_budget(M,"a",lambda p:3,initial_max=5,total_max=9)
def test_digest():assert len(asset_delivery_digest(M,["a"]))==64
def test_changes():assert asset_delivery_changes(M,M,["a"])["added"]==()
def test_shared():assert asset_shared_files(M,["a","b"])==("b.js",)
def test_entries():assert asset_entry_budgets(M,["a"],lambda p:1)["c"]["total_bytes"]==1
def test_preload():assert asset_preload_budget(M,"a",lambda p:2,maximum=1)["files"]==()
