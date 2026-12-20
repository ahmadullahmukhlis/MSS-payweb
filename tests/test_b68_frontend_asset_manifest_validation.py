import pytest
from pyweb.frontend_asset_manifest_validation import validate_manifest
def test_cycle(): assert validate_manifest({"a":{"file":"a.js","imports":["b"]},"b":{"file":"b.js","imports":["a"]}},["a"])==["a","b"]
def test_deep():
    m={str(i):{"file":"x.js","imports":[str(i+1)] if i<1200 else []} for i in range(1201)}
    assert len(validate_manifest(m,["0"]))==1201
def test_dynamic(): assert validate_manifest({"a":{"file":"a.js","dynamicImports":["b"]},"b":{"file":"b.js"}},["a"])==["a","b"]
def test_node_budget():
    with pytest.raises(ValueError): validate_manifest({"a":{"file":"a.js","imports":["b"]},"b":{"file":"b.js"}},["a"],maximum=1)
def test_edge_budget():
    with pytest.raises(ValueError): validate_manifest({"a":{"file":"a.js","css":["x.css","y.css"]}},["a"],max_edges=1)
@pytest.mark.parametrize("row,entries",[({"file":"a.js","css":"x.css"},["a"]),({"file":"a.js","imports":[1]},["a"]),({"file":"a.js"}, "a"),({"file":"../a.js"},["a"]),({"file":"a\n.js"},["a"])])
def test_invalid(row,entries):
    with pytest.raises(ValueError): validate_manifest({"a":row},entries)
