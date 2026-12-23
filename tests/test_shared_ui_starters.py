import pytest
from pyweb.scaffold import frontend

@pytest.mark.parametrize("kind", ["angular","react","vue","svelte","vanilla","next","nuxt"])
def test_shared_assets_in_starter(tmp_path, kind):
    frontend(tmp_path, kind)
    public = tmp_path / "frontend" / "public"
    assert "mss-form" in (public / "mss-ui.js").read_text()
    assert "mss-table" in (public / "mss-ui.js").read_text()
    assert (public / "mss-ui.css").is_file()
