import json
import shutil
from pathlib import Path
import pytest
from pyweb.scaffold import frontend
from pyweb.frontend_update import prepare_frontend_start,update_frontend

@pytest.fixture
def generated(tmp_path):
    frontend(tmp_path,"angular")
    return tmp_path,tmp_path/"frontend"

def test_startup_restores_missing_entry(generated):
    root,target=generated
    entry=target/"public/mss-workspace.js"
    original=entry.read_bytes();entry.unlink()
    result=prepare_frontend_start(root)
    assert "mss-workspace.js" in result["changed"]
    assert entry.read_bytes()==original

def test_startup_restores_missing_module(generated):
    root,target=generated
    path=target/"public/core/resource-registry.js";path.unlink()
    assert "core/resource-registry.js" in prepare_frontend_start(root)["changed"]
    assert path.is_file()

def test_existing_custom_asset_preserved(generated):
    root,target=generated
    path=target/"public/mss-ui.js";path.write_text("// custom")
    prepare_frontend_start(root)
    assert path.read_text()=="// custom"

def test_existing_configuration_not_migrated_implicitly(generated):
    root,target=generated
    path=target/"public/mss-config.js"
    old="register: 'register', dashboard: 'dashboard'"
    path.write_text(old)
    prepare_frontend_start(root)
    assert path.read_text()==old

def test_missing_public_directory(generated):
    root,target=generated
    shutil.rmtree(target/"public")
    prepare_frontend_start(root)
    assert (target/"public/mss-workspace.js").is_file()
    assert (target/"public/mss-logo.png").is_file()

def test_mapping_repaired_and_backed_up(generated):
    root,target=generated
    p=target/"angular.json";data=json.loads(p.read_text())
    data["projects"]["pyweb"]["architect"]["build"]["options"]["assets"]=["src/custom"]
    p.write_text(json.dumps(data));before=p.read_bytes()
    result=prepare_frontend_start(root)
    assert (Path(result["backup"])/"angular.json").read_bytes()==before
    assert len(json.loads(p.read_text())["projects"]["pyweb"]["architect"]["build"]["options"]["assets"])==2

def test_noop_healthy_project(generated):
    root,target=generated
    assert prepare_frontend_start(root)=={"changed":[],"backup":None}

def test_unrelated_angular_project_ignored(generated):
    root,target=generated
    (target/"src/index.html").write_text("<html></html>")
    # Current managed starters identify themselves in app.ts, not just index.html.
    (target/"src/app.ts").write_text("export class UnrelatedApp {}")
    (target/"public/mss-workspace.js").unlink()
    assert not prepare_frontend_start(root)["changed"]
    assert not (target/"public/mss-workspace.js").exists()

def test_symlinked_asset_rejected(generated):
    root,target=generated
    p=target/"public/mss-workspace.js";p.unlink()
    outside=root/"outside";outside.write_text("keep");p.symlink_to(outside)
    with pytest.raises(ValueError,match="repair failed"):prepare_frontend_start(root)
    assert outside.read_text()=="keep"

def test_explicit_update_still_refreshes(generated):
    root,target=generated
    p=target/"public/mss-ui.js";p.write_text("// old")
    update_frontend(root,apply=True)
    assert p.read_text()!="// old"
