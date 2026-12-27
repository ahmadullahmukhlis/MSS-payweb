import pytest
from pyweb.frontend_asset_manifest_validation import validate_manifest

@pytest.mark.parametrize("path", ["a//b.js", "./main.js", "a/./main.js", "a/../main.js", "main.js/"])
@pytest.mark.parametrize("field", ["file", "css", "assets"])
def test_ambiguous_asset_paths_rejected(path, field):
    row = {"file": "main.js"}
    row[field] = path if field == "file" else [path]
    with pytest.raises(ValueError, match="Invalid asset path"):
        validate_manifest({"main": row}, ["main"])

def test_nested_asset_paths_accepted():
    assert validate_manifest({"main": {"file": "js/main.js", "css": ["css/main.css"]}}, ["main"]) == ["main"]
