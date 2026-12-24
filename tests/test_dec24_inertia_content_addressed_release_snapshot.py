import json,hashlib
import pytest
from pyweb.inertia_asset_manifest import entry_release_snapshot,content_verified_inertia

MANIFEST={"app":{"file":"app.js","imports":["vendor"],"css":["app.css"],"assets":["logo.svg"]},
          "vendor":{"file":"vendor.js"}}

@pytest.fixture
def release(tmp_path):
    for name,data in {"app.js":b"a","vendor.js":b"b","app.css":b"c","logo.svg":b"d"}.items():
        (tmp_path/name).write_bytes(data)
    path=tmp_path/"manifest.json"
    path.write_text(json.dumps(MANIFEST))
    return tmp_path,path

def test_content_snapshot_and_version(release):
    root,path=release
    report=entry_release_snapshot(MANIFEST,"app",root)
    assert report["total_bytes"]==4
    assert report["files"]["logo.svg"]=={"bytes":1,"sha256":hashlib.sha256(b"d").hexdigest()}
    first=content_verified_inertia(path,"app",root,expected=report["version"])
    assert first.asset_url=="/assets/app.js"
    assert first.version==report["version"]
    (root/"vendor.js").write_bytes(b"x")
    assert content_verified_inertia(path,"app",root).version!=first.version
    with pytest.raises(ValueError):content_verified_inertia(path,"app",root,expected=first.version)

def test_budget_and_missing_file(release):
    root,path=release
    with pytest.raises(ValueError):entry_release_snapshot(MANIFEST,"app",root,maximum=3)
    (root/"logo.svg").unlink()
    with pytest.raises(FileNotFoundError):entry_release_snapshot(MANIFEST,"app",root)

def test_external_symlink_denied(release,tmp_path):
    root,path=release
    outside=tmp_path.parent/(tmp_path.name+"-outside")
    outside.write_bytes(b"x")
    try:
        (root/"logo.svg").unlink()
        (root/"logo.svg").symlink_to(outside)
        with pytest.raises(ValueError):entry_release_snapshot(MANIFEST,"app",root)
    finally:outside.unlink()

def test_invalid_expected_version(release):
    root,path=release
    with pytest.raises(ValueError):content_verified_inertia(path,"app",root,expected="é"*64)
