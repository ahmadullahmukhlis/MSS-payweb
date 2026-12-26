import pytest
from pyweb.filesystem_download_metadata import download_manifest

def test_preflight_before_open(tmp_path):
    missing=tmp_path/"missing"
    with pytest.raises(ValueError):download_manifest([("a",missing),("a",missing)])
    with pytest.raises(ValueError):download_manifest([],maximum=-1)
    with pytest.raises(ValueError):download_manifest([("a",missing),("b",)])
    a=tmp_path/"a";a.write_bytes(b"abc")
    b=tmp_path/"b";b.write_bytes(b"de")
    assert sum(v.size for v in download_manifest([("a",a),("b",b)],maximum=5).values())==5
    with pytest.raises(ValueError):download_manifest([("a",a),("b",b)],maximum=4)
