import pytest
from pyweb import inertia_asset_manifest as m
def manifest():return {"src/app.js":{"file":"app-a.js","imports":["shared.js"],"css":["app.css"]},"shared.js":{"file":"shared-a.js","css":["shared.css"]}}

def test_validate_asset():
    with pytest.raises(ValueError):m.validate_asset("../app.js")

def test_validate_graph():
    with pytest.raises(ValueError):m.validate_graph({"a":{"file":"a.js","imports":["missing"]}})

def test_read_graph(tmp_path):
    import json
    p=tmp_path/"manifest.json";p.write_text(json.dumps(manifest()))
    assert m.read_graph(p)[0]["shared.js"]["file"]=="shared-a.js"

def test_dependency_order():
    assert m.dependency_order(manifest(),"src/app.js")==("shared.js","src/app.js")

def test_entry_inventory():
    assert m.entry_inventory(manifest(),"src/app.js")["styles"]==("shared.css","app.css")

def test_validate_prefix():
    with pytest.raises(ValueError):m.validate_prefix("//assets/")

def test_entry_urls():
    assert m.entry_urls(manifest(),"src/app.js")["entry"]=="/assets/app-a.js"

def test_require_asset_files(tmp_path):
    for name in ("app-a.js","shared-a.js","app.css","shared.css"):(tmp_path/name).write_text("x")
    assert m.require_asset_files(tmp_path,manifest(),"src/app.js")["entry"]=="app-a.js"

def test_graph_changes():
    assert m.graph_changes(manifest(),manifest(),"src/app.js")["added"]==()

def test_verified_inertia(tmp_path):
    import json
    p=tmp_path/"manifest.json";p.write_text(json.dumps(manifest()))
    for name in ("app-a.js","shared-a.js","app.css","shared.css"):(tmp_path/name).write_text("x")
    assert m.verified_inertia(p,"src/app.js",tmp_path).asset_url=="/assets/app-a.js"
