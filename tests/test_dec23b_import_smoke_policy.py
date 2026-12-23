from pyweb.release_installed_import_smoke import *
MODULES=("json","email.message")
def test_import_manifest_json(tmp_path):
    assert import_manifest_json(MODULES)=='["json","email.message"]'

def test_import_manifest_parse(tmp_path):
    assert import_manifest_parse(import_manifest_json(MODULES))==MODULES

def test_import_manifest_read(tmp_path):
    assert (tmp_path.joinpath("imports").write_text(import_manifest_json(MODULES)),import_manifest_read(tmp_path/"imports"))[1]==MODULES

def test_import_manifest_union(tmp_path):
    assert import_manifest_union(MODULES,("sys",))==("json","email.message","sys")

def test_import_manifest_select(tmp_path):
    assert import_manifest_select(MODULES,"email")==("email.message",)

def test_import_manifest_verify(tmp_path):
    assert import_manifest_verify(MODULES,import_manifest_digest(MODULES))

def test_import_smoke_manifest(tmp_path):
    assert (tmp_path.joinpath("imports").write_text(import_manifest_json(MODULES)),import_smoke_manifest(tmp_path/"imports",cwd=tmp_path))[1]["ready"]

def test_import_smoke_root_report(tmp_path):
    assert import_smoke_root_report(MODULES,cwd=tmp_path)["email"]["ready"]

def test_import_smoke_require_compatible(tmp_path):
    assert import_smoke_require_compatible(("json",),MODULES,cwd=tmp_path)["ready"]

def test_import_smoke_retry(tmp_path):
    assert import_smoke_retry(("json",),cwd=tmp_path)["attempts"]==1
