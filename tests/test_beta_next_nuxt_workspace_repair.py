import pytest
from pyweb.scaffold import new_project
from pyweb.frontend_update import prepare_frontend_start


@pytest.mark.parametrize("kind",["next","nuxt"])
def test_startup_repairs_missing_workspace_without_overwriting_custom_config(tmp_path,monkeypatch,kind):
    monkeypatch.chdir(tmp_path)
    root=new_project("demo_"+kind,kind)
    public=root/"frontend/public"
    workspace=public/"mss-workspace.js"
    config=public/"mss-config.js"
    original=workspace.read_bytes()
    workspace.unlink()
    custom=config.read_bytes()+b"\n// local custom configuration\n"
    config.write_bytes(custom)
    result=prepare_frontend_start(root)
    assert "mss-workspace.js" in result["changed"]
    assert workspace.read_bytes()==original
    assert config.read_bytes()==custom
    assert prepare_frontend_start(root)["changed"]==[]
