import json
import pytest
from pyweb.inertia_asset_manifest import from_manifest

def test_manifest(tmp_path):
    p=tmp_path/"manifest.json"
    p.write_text(json.dumps({"app":{"file":"app.123.js"}}))
    first=from_manifest(p,"app")
    assert first.asset_url=="/assets/app.123.js"
    p.write_text(json.dumps({"app":{"file":"app.456.js"}}))
    assert from_manifest(p,"app").version!=first.version
    p.write_text(json.dumps({"app":{"file":"../bad.js"}}))
    with pytest.raises(ValueError): from_manifest(p,"app")
