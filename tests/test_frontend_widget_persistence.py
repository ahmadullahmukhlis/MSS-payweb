import pytest
from pyweb.scaffold import frontend


@pytest.mark.parametrize("kind", ["angular", "react", "vue", "svelte", "vanilla", "next", "nuxt"])
def test_widget_persistence_is_packaged(tmp_path, kind):
    frontend(tmp_path, kind)
    module = tmp_path / "frontend/public/core/widget-persistence.js"
    assert module.is_file()
    source = module.read_text()
    assert "export function bindWidgetPersistence" in source
    assert "export function bindFilePreviewUpload" in source
    assert "api.update(recordId,body)" in source
    assert "Authentication required" in source
