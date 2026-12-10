import pytest
from pyweb.frontend_asset_manifest_validation import validate_manifest
def test_manifest():
    manifest={"main":{"file":"assets/main.js","imports":["shared"]},"shared":{"file":"assets/shared.js","css":["assets/main.css"]}}
    assert validate_manifest(manifest,["main"])==["main","shared"]
    manifest["shared"]["file"]="../secret"
    with pytest.raises(ValueError):validate_manifest(manifest,["main"])
