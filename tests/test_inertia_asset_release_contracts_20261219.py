import pytest
from pyweb import inertia_asset_version_manifest as m
def manifest():return {"app":{"file":"assets/app.js","css":["assets/app.css"]}}

def test_validate_manifest():
    with pytest.raises(ValueError):m.validate_manifest({"app":{"file":"../bad.js"}})

def test_asset_path():
    assert m.asset_path("assets/main.js")=="/assets/main.js"

def test_asset_version():
    assert m.asset_version(manifest())==m.versioned_inertia(manifest(),"app").version

def test_entry_names():
    assert m.entry_names(manifest())==("app",)

def test_entry_assets():
    assert m.entry_assets(manifest(),"app")==("/assets/app.js","/assets/app.css")

def test_asset_inventory():
    assert len(m.asset_inventory(manifest()))==2

def test_release_changes():
    assert m.release_changes(manifest(),{"app":{"file":"new.js"}})["changed"]==("app",)

def test_release_report():
    assert m.release_report(manifest())["entries"]==("app",)

def test_require_version():
    with pytest.raises(ValueError):m.require_version(manifest(),"old")

def test_checked_inertia():
    assert m.checked_inertia(manifest(),"app").asset_url=="/assets/app.js"
