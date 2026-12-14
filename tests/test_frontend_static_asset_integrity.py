import pytest
from pyweb.frontend_static_asset_integrity import integrity_manifest
def test_integrity(tmp_path):
    (tmp_path/"app.js").write_bytes(b"hello")
    assert integrity_manifest(tmp_path,["app.js"])["app.js"].startswith("sha384-")
    with pytest.raises(ValueError):integrity_manifest(tmp_path,["../secret"])
    with pytest.raises(ValueError):integrity_manifest(tmp_path,["app.js"],max_bytes=2)
