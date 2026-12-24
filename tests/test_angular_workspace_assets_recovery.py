import json
from pathlib import Path
import pytest
from pyweb.scaffold import frontend
from pyweb.frontend_update import update_frontend
from pyweb.shared_ui import angular_public_assets

def config(target):
    return json.loads((target/"angular.json").read_text())

def options(data):
    return data["projects"]["pyweb"]["architect"]["build"]

def test_generated_angular_assets(tmp_path):
    frontend(tmp_path,"angular")
    t=tmp_path/"frontend"
    assert (t/"public/mss-workspace.js").is_file()
    assert options(config(t))["options"]["assets"].count({"glob":"**/*","input":"public","output":"/"})==1

def test_missing_entry_restored(tmp_path):
    frontend(tmp_path,"angular")
    p=tmp_path/"frontend/public/mss-workspace.js"
    original=p.read_bytes();p.unlink()
    assert "mss-workspace.js" in update_frontend(tmp_path)["changed"]
    assert not p.exists()
    update_frontend(tmp_path,apply=True)
    assert p.read_bytes()==original

def test_missing_public_restored(tmp_path):
    import shutil
    frontend(tmp_path,"angular")
    t=tmp_path/"frontend"
    shutil.rmtree(t/"public")
    update_frontend(tmp_path,apply=True)
    assert (t/"public/mss-workspace.js").is_file()
    assert (t/"public/core/resource-registry.js").is_file()

def test_repair_angular_config_and_backup(tmp_path):
    frontend(tmp_path,"angular")
    t=tmp_path/"frontend";p=t/"angular.json";data=config(t)
    options(data)["options"]["assets"]=["src/custom"]
    p.write_text(json.dumps(data));original=p.read_bytes()
    result=update_frontend(tmp_path,apply=True)
    assert "angular.json" in result["changed"]
    assert (Path(result["backup"])/"angular.json").read_bytes()==original
    assert options(config(t))["options"]["assets"]==["src/custom",{"glob":"**/*","input":"public","output":"/"}]

def test_configuration_override():
    data={"projects":{"pyweb":{"architect":{"build":{"options":{},
          "configurations":{"development":{"assets":[]},"production":{"optimization":True}}}}}}}
    assert angular_public_assets(data)
    build=options(data)
    assert build["configurations"]["development"]["assets"]==build["options"]["assets"]
    assert not angular_public_assets(data)

def test_idempotent_update(tmp_path):
    frontend(tmp_path,"angular")
    update_frontend(tmp_path,apply=True)
    assert not update_frontend(tmp_path)["changed"]

def test_preserves_user_configuration(tmp_path):
    frontend(tmp_path,"angular")
    t=tmp_path/"frontend";p=t/"public/mss-config.js"
    original=p.read_text()+"\n// user customization\n";p.write_text(original)
    app=t/"src/app.ts";before=app.read_bytes()
    (t/"public/mss-workspace.js").unlink()
    update_frontend(tmp_path,apply=True)
    assert p.read_text()==original and app.read_bytes()==before

def test_preview_does_not_modify_config(tmp_path):
    frontend(tmp_path,"angular")
    t=tmp_path/"frontend";p=t/"angular.json";data=config(t)
    options(data)["options"].pop("assets")
    p.write_text(json.dumps(data));before=p.read_bytes()
    assert "angular.json" in update_frontend(tmp_path)["changed"]
    assert p.read_bytes()==before

def test_symlink_rejected(tmp_path):
    frontend(tmp_path,"angular")
    p=tmp_path/"frontend/public/mss-workspace.js"
    p.unlink();outside=tmp_path/"outside.js";outside.write_text("keep");p.symlink_to(outside)
    with pytest.raises(ValueError):update_frontend(tmp_path,apply=True)
    assert outside.read_text()=="keep"

def test_unrelated_frontend_not_overwritten(tmp_path):
    t=tmp_path/"frontend";(t/"public").mkdir(parents=True);(t/"package.json").write_text("{}")
    with pytest.raises(ValueError):update_frontend(tmp_path,apply=True)
