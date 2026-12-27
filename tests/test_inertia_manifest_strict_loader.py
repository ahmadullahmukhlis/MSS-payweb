import pytest
from pyweb.inertia_asset_manifest import from_manifest

@pytest.mark.parametrize("raw", [
    '{"main":{"file":"a.js"},"main":{"file":"b.js"}}',
    '{"main":{"file":"a.js","imports":["missing"]}}',
    '{"main":{"file":"../a.js"}}',
    '{"main":{"file":"a.js","value":NaN}}',
])
def test_standard_loader_rejects_invalid_manifest(tmp_path, raw):
    path = tmp_path / "manifest.json"
    path.write_text(raw)
    with pytest.raises(ValueError):
        from_manifest(path, "main")

def test_standard_loader_rejects_unknown_entry(tmp_path):
    path = tmp_path / "manifest.json"
    path.write_text('{"main":{"file":"a.js"}}')
    with pytest.raises(ValueError, match="Unknown manifest entry"):
        from_manifest(path, "other")
