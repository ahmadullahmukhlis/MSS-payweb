import pytest
from pyweb import frontend_build_artifact_verifier as m
import hashlib
def build(tmp_path):
    (tmp_path/"app.js").write_bytes(b"abc")
    return tmp_path

def test_validate_artifact_names():
    with pytest.raises(ValueError):m.validate_artifact_names(["../x"])

def test_artifact_path(tmp_path):
    assert m.artifact_path(build(tmp_path),"app.js").name=="app.js"

def test_artifact_digest(tmp_path):
    assert m.artifact_digest(build(tmp_path),"app.js")["sha256"]==hashlib.sha256(b"abc").hexdigest()

def test_artifact_manifest(tmp_path):
    assert m.artifact_manifest(build(tmp_path),["app.js"])["app.js"]["bytes"]==3

def test_manifest_size():
    assert m.manifest_size({"a":{"bytes":3}})==3

def test_manifest_changes():
    assert m.manifest_changes({"a":1},{"a":2})["changed"]==("a",)

def test_verify_manifest(tmp_path):
    root=build(tmp_path);manifest=m.artifact_manifest(root,["app.js"]);assert not any(m.verify_manifest(root,manifest).values())

def test_require_manifest(tmp_path):
    root=build(tmp_path)
    with pytest.raises(ValueError):m.require_manifest(root,{"app.js":{"bytes":3,"sha256":"0"*64}})

def test_manifest_json():
    assert m.manifest_json({"b":2,"a":1})=='{"a":1,"b":2}'

def test_artifact_report(tmp_path):
    assert m.artifact_report(build(tmp_path),["app.js"])["count"]==1
