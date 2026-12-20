import pytest
from pyweb import frontend_asset_manifest_validation as m
def manifest():return {"main":{"file":"main.js","css":["main.css"],"imports":["shared"],"dynamicImports":["lazy"]},"shared":{"file":"shared.js","assets":["logo.svg"]},"lazy":{"file":"lazy.js"}}

def test_entry_names():
    assert m.entry_names(manifest())==("lazy","main","shared")

def test_dependency_names():
    assert m.dependency_names(manifest(),"main")==("lazy","shared")

def test_static_dependencies():
    assert m.static_dependencies(manifest(),"main")==("shared",)

def test_entry_file():
    assert m.entry_file(manifest(),"main")=="main.js"

def test_asset_inventory():
    assert "logo.svg" in m.asset_inventory(manifest(),["main"])

def test_stylesheet_files():
    assert m.stylesheet_files(manifest(),"main")==("main.css",)

def test_preload_files():
    assert m.preload_files(manifest(),"main")==("shared.js",)

def test_dynamic_files():
    assert m.dynamic_files(manifest(),"main")==("lazy.js",)

def test_asset_report():
    assert m.asset_report(manifest(),"main")["entry"]=="main.js"

def test_unreachable_entries():
    assert m.unreachable_entries(manifest(),["shared"])==("lazy","main")
