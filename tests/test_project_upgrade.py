from pathlib import Path
import pytest
from pyweb.scaffold import frontend
from pyweb.frontend_update import update_frontend
from pyweb.backend_update import update_backend, ANCHOR


def test_backend_upgrade(tmp_path):
    main = tmp_path / "main.py"
    original = ANCHOR + "\n# custom application\n"
    main.write_text(original)
    assert update_backend(tmp_path)["changed"] == ["main.py"]
    assert main.read_text() == original
    result = update_backend(tmp_path, apply=True)
    assert (Path(result["backup"]) / "main.py").read_text() == original
    assert "password_recovery_router(auth," in main.read_text()
    assert "install_fortify(app,auth,deliver=delivery_from_env())" in main.read_text()
    assert "# custom application" in main.read_text()
    assert update_backend(tmp_path, apply=True)["changed"] == []


def test_backend_custom_entrypoint_is_not_overwritten(tmp_path):
    main = tmp_path / "main.py"
    main.write_text("app = None\n")
    with pytest.raises(ValueError, match="Custom application"):
        update_backend(tmp_path, apply=True)
    assert main.read_text() == "app = None\n"


@pytest.mark.parametrize("kind", ["angular", "react", "vue", "svelte", "vanilla", "next", "nuxt"])
def test_frontend_upgrade(tmp_path, kind):
    frontend(tmp_path, kind)
    public = tmp_path / "frontend/public"
    workspace = public / "mss-workspace.js"
    config = public / "mss-config.js"
    original = workspace.read_bytes()
    workspace.write_text("// old shared workspace")
    custom = "export const custom = true;"
    config.write_text(config.read_text() + "\n" + custom)
    resources = public / "resources"
    resources.mkdir(exist_ok=True)
    resource = resources / "products.js"
    resource.write_text("// custom resource")
    before = config.read_bytes()
    assert "mss-workspace.js" in update_frontend(tmp_path)["changed"]
    assert workspace.read_text() == "// old shared workspace"
    result = update_frontend(tmp_path, apply=True)
    assert workspace.read_bytes() == original
    assert (Path(result["backup"]) / "mss-workspace.js").read_text() == "// old shared workspace"
    assert config.read_bytes() == before
    assert resource.read_text() == "// custom resource"
    assert update_frontend(tmp_path, apply=True)["changed"] == []


def test_angular_workspace_runtime_loader_upgrade(tmp_path):
    from pyweb.frontend_update import prepare_frontend_start
    frontend(tmp_path, "angular")
    src = tmp_path / "frontend/src"
    index = src / "index.html"
    app = src / "app.ts"
    tag = '<script type="module" src="/mss-workspace.js"></script>'
    loader = " const workspaceUrl='/mss-workspace.js';\n await import(/* @vite-ignore */ workspaceUrl);\n if(!this.alive)return;\n"
    assert tag not in index.read_text()
    assert loader in app.read_text()
    old_index = index.read_text().replace("</head>", tag + "</head>")
    old_app = app.read_text().replace(loader, "", 1) + "\n// custom code\n"
    index.write_text(old_index)
    app.write_text(old_app)
    workspace = tmp_path / "frontend/public/mss-workspace.js"
    workspace.unlink()
    preview = update_frontend(tmp_path)
    assert {"src/index.html", "src/app.ts", "mss-workspace.js"} <= set(preview["changed"])
    assert index.read_text() == old_index
    result = prepare_frontend_start(tmp_path)
    assert workspace.is_file()
    assert tag not in index.read_text()
    assert loader in app.read_text()
    assert "// custom code" in app.read_text()
    assert (Path(result["backup"]) / "src/index.html").read_text() == old_index
    assert (Path(result["backup"]) / "src/app.ts").read_text() == old_app
    assert prepare_frontend_start(tmp_path)["changed"] == []


def test_existing_password_recovery_gets_fortify(tmp_path):
    from pyweb.backend_update import INSTALL
    main=tmp_path/"main.py"
    original=ANCHOR+"\n"+INSTALL+"\n# custom code\n"
    main.write_text(original)
    assert update_backend(tmp_path)["changed"]==["main.py"]
    result=update_backend(tmp_path,apply=True)
    assert (Path(result["backup"])/"main.py").read_text()==original
    assert main.read_text().count("password_recovery_router(auth,")==1
    assert "install_fortify(app,auth,deliver=delivery_from_env())" in main.read_text()
    assert "# custom code" in main.read_text()
    assert update_backend(tmp_path,apply=True)["changed"]==[]
