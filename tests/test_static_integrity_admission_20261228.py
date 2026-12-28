import pytest
from pyweb import frontend_static_asset_integrity as m

def test_legacy_inventory_is_bounded(tmp_path):
    from itertools import repeat
    for names in (None,[[]],["a.js","a.js"],repeat("a.js")):
        with pytest.raises(ValueError):m.integrity_manifest(tmp_path,names)

def test_legacy_aggregate_budget(tmp_path):
    for name in ("a.js","b.js"):(tmp_path/name).write_bytes(b"abc")
    with pytest.raises(ValueError):m.integrity_manifest(tmp_path,["a.js","b.js"],max_total=5)

def test_digest_size_preflight():
    with pytest.raises(ValueError):m.validate_sri("sha384-"+"A"*100000)

def test_missing_assets_count_as_mismatches(tmp_path):
    (tmp_path/"a.js").write_bytes(b"a")
    snapshot=m.integrity_snapshot(tmp_path,["a.js"])
    (tmp_path/"a.js").unlink()
    assert m.integrity_release_report(tmp_path,snapshot)=={"assets":1,"mismatches":("a.js",),"valid":False}

def test_snapshot_digest_admission(tmp_path):
    (tmp_path/"a.js").write_bytes(b"a")
    snapshot=m.integrity_snapshot(tmp_path,["a.js"])
    with pytest.raises(ValueError):m.integrity_validate_snapshot({**snapshot,"digest":"é"*64})
