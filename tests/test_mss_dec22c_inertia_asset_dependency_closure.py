from pyweb import inertia_asset_version_manifest as m
import pytest
manifest={'app':{'file':'app.js','imports':['vendor'],'css':['app.css']},'vendor':{'file':'vendor.js'}}

def test_asset_dependency_graph():
    assert m.asset_dependency_graph(manifest)=={'app':('vendor',),'vendor':()}

def test_asset_dependency_order():
    assert m.asset_dependency_order(manifest,'app')==('vendor','app')

def test_asset_dependency_files():
    assert m.asset_dependency_files(manifest,'app')==('/vendor.js','/app.js','/app.css')

def test_asset_dependency_stylesheets():
    assert m.asset_dependency_stylesheets(manifest,'app')==('/app.css',)

def test_asset_dependency_preload():
    assert m.asset_dependency_preload(manifest,'app')==('/vendor.js',)

def test_asset_dependency_subset():
    assert tuple(m.asset_dependency_subset(manifest,'app'))==('vendor','app')

def test_asset_dependency_report():
    assert m.asset_dependency_report(manifest,'app')['preload']==('/vendor.js',)

def test_asset_dependency_preflight():
    assert _preflight()['total_bytes']==3

def test_asset_dependency_version():
    assert len(m.asset_dependency_version(manifest,'app'))==64

def test_asset_dependency_require_version():
    assert m.asset_dependency_require_version(manifest,'app',m.asset_dependency_version(manifest,'app'))==m.asset_dependency_version(manifest,'app')

def _preflight():
    from tempfile import TemporaryDirectory
    from pathlib import Path
    with TemporaryDirectory() as root:
        for name in ('app.js','vendor.js','app.css'):Path(root,name).write_bytes(b'x')
        return m.asset_dependency_preflight(manifest,'app',root)
