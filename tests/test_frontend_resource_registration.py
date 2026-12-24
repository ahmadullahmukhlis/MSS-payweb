import pytest
from pyweb.scaffold import frontend
from pyweb.cli_frontend_resource import frontend_resource_plan
from pyweb.frontend_resource_registration import register_frontend_resource


@pytest.mark.parametrize("kind", ["angular", "react", "vue", "svelte", "vanilla", "next", "nuxt"])
def test_register_generated_resource(tmp_path, kind):
    (tmp_path / "main.py").touch()
    frontend(tmp_path, kind)
    for name, source in frontend_resource_plan("Product", "products").items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source)
    config = tmp_path / "frontend/public/mss-config.js"
    assert register_frontend_resource(tmp_path, "products", "Products")
    assert '"slug": "products"' in config.read_text()
    before = config.read_bytes()
    assert not register_frontend_resource(tmp_path, "products", "Products")
    with pytest.raises(ValueError):
        register_frontend_resource(tmp_path, "products", "Other")
    with pytest.raises(ValueError):
        register_frontend_resource(tmp_path, "../escape")
    with pytest.raises(ValueError):
        register_frontend_resource(tmp_path, "missing")
    assert config.read_bytes() == before
