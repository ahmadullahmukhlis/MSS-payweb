from pyweb.frontend_build_artifact_verifier import *
import hashlib
MANIFEST={"app.js":{"bytes":3,"sha256":hashlib.sha256(b"abc").hexdigest()}}
def test_validate_manifest(tmp_path):
    assert validate_manifest(MANIFEST)==MANIFEST

def test_manifest_digest(tmp_path):
    assert len(manifest_digest(MANIFEST))==64

def test_manifest_parse(tmp_path):
    assert manifest_parse(manifest_json(MANIFEST))==MANIFEST

def test_manifest_select(tmp_path):
    assert manifest_select(MANIFEST,["app.js"])==MANIFEST

def test_manifest_extensions(tmp_path):
    assert manifest_extensions(MANIFEST)=={".js":3}

def test_manifest_require_budget(tmp_path):
    assert manifest_require_budget(MANIFEST,3)==MANIFEST

def test_manifest_require_names(tmp_path):
    assert manifest_require_names(MANIFEST,["app.js"])==MANIFEST

def test_manifest_verify_digest(tmp_path):
    assert manifest_verify_digest(MANIFEST,manifest_digest(MANIFEST))

def test_manifest_read(tmp_path):
    assert (tmp_path.joinpath("manifest").write_text(manifest_json(MANIFEST)),manifest_read(tmp_path/"manifest"))[1]==MANIFEST

def test_manifest_verify_selected(tmp_path):
    assert (tmp_path.joinpath("app.js").write_bytes(b"abc"),manifest_verify_selected(tmp_path,MANIFEST,["app.js"]))[1]
