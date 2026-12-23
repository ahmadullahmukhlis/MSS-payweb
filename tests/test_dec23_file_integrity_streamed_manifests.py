import io
import pytest
from pyweb import file_integrity as f

def test_file_integrity_operations(tmp_path):
    source=tmp_path/"source"; source.write_bytes(b"abc")
    expected=f.digest_bytes(b"abc")
    assert f.digest_file_multiple(source)["sha256"]==expected
    assert f.verify_file_multiple(source,{"sha256":expected})
    manifest=f.relative_manifest(tmp_path,["source"])
    assert manifest=={"source":{"size":3,"sha256":expected}}
    assert f.verify_relative_manifest(tmp_path,manifest)
    assert f.manifest_difference({},manifest)["added"]==("source",)
    assert f.manifest_digest(manifest)==f.manifest_digest(dict(manifest))
    assert f.file_matches_entry(source,manifest["source"])
    target=tmp_path/"target"
    assert f.atomic_stream_verified(target,io.BytesIO(b"abc"),expected)==3
    assert target.read_bytes()==b"abc"
    with pytest.raises(ValueError): f.atomic_stream_verified(target,io.BytesIO(b"bad"),expected)
    assert target.read_bytes()==b"abc"
    assert f.atomic_copy_verified(source,tmp_path/"copy",expected)==3
    assert f.digest_ranges(source,[(0,1),(1,2)])==(f.digest_bytes(b"a"),f.digest_bytes(b"bc"))
    with pytest.raises(ValueError): f.relative_manifest(tmp_path,["source"],maximum_bytes=2)
    with pytest.raises(ValueError): f.atomic_stream_verified(target,io.BytesIO(b"abc"),expected,maximum=2)
