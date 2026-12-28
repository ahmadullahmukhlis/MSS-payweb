import pytest
from pyweb import frontend_build_artifact_verifier as m

def test_shared_path_validation(tmp_path):
    for name in ("a\nb","a:b","a"*4097,"a//b"):
        with pytest.raises(ValueError):m.verify_artifacts(tmp_path,[name])
        with pytest.raises(ValueError):m.validate_artifact_names([name])

def test_missing_manifest_files_reported(tmp_path):
    (tmp_path/"a.js").write_bytes(b"a")
    (tmp_path/"b.js").write_bytes(b"b")
    manifest=m.artifact_manifest(tmp_path,["a.js","b.js"])
    (tmp_path/"a.js").unlink()
    (tmp_path/"b.js").write_bytes(b"c")
    assert m.verify_manifest(tmp_path,manifest)=={"added":(),"removed":("a.js",),"changed":("b.js",)}
    with pytest.raises(ValueError):m.require_manifest(tmp_path,manifest)

def test_limits_and_expected_digest_preflight(tmp_path):
    (tmp_path/"a.js").write_bytes(b"a")
    with pytest.raises(ValueError):m.artifact_manifest(tmp_path,["a.js"],max_file_bytes=True)
    manifest=m.artifact_manifest(tmp_path,["a.js"])
    for value in (None,"é"*64,"x"*64):assert m.manifest_verify_digest(manifest,value) is False

def test_parser_handles_invalid_encoding_and_depth():
    for value in ("\ud800","["*2000+"]"*2000):
        with pytest.raises(ValueError):m.manifest_parse(value)

def test_digest_rejects_oversize_and_empty(tmp_path):
    path=tmp_path/"a.js";path.write_bytes(b"abc")
    with pytest.raises(ValueError):m.artifact_digest(tmp_path,"a.js",max_bytes=2)
    path.write_bytes(b"")
    with pytest.raises(ValueError):m.artifact_digest(tmp_path,"a.js")
