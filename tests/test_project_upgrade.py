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
