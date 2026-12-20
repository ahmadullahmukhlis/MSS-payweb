import pytest
from pyweb import frontend_static_asset_integrity as m
def asset(tmp_path):
    (tmp_path/"app.js").write_bytes(b"hello")
    return tmp_path

def test_validate_asset_names():
    with pytest.raises(ValueError):m.validate_asset_names(["../secret"])

def test_validate_sri():
    with pytest.raises(ValueError):m.validate_sri("sha384-a")

def test_bounded_manifest(tmp_path):
    assert m.bounded_manifest(asset(tmp_path),["app.js"])==m.integrity_manifest(tmp_path,["app.js"])

def test_validate_manifest():
    with pytest.raises(ValueError):m.validate_manifest({"app.js":"bad"})

def test_verify_assets(tmp_path):
    assert m.verify_assets(asset(tmp_path),m.bounded_manifest(tmp_path,["app.js"]))==()

def test_require_integrity(tmp_path):
    root=asset(tmp_path);expected=m.bounded_manifest(root,["app.js"]);(root/"app.js").write_bytes(b"changed")
    with pytest.raises(ValueError):m.require_integrity(root,expected)

def test_integrity_changes(tmp_path):
    s=m.bounded_manifest(asset(tmp_path),["app.js"]);assert m.integrity_changes(s,s)["changed"]==()

def test_manifest_json(tmp_path):
    assert '"app.js"' in m.manifest_json(m.bounded_manifest(asset(tmp_path),["app.js"]))

def test_asset_tag(tmp_path):
    s=m.bounded_manifest(asset(tmp_path),["app.js"]);assert 'integrity="sha384-' in m.asset_tag("app.js",s)

def test_release_tags(tmp_path):
    s=m.bounded_manifest(asset(tmp_path),["app.js"]);assert len(m.release_tags(["app.js"],s))==1
