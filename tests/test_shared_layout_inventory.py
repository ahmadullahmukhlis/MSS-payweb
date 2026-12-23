import pytest
from pyweb.scaffold import frontend
@pytest.mark.parametrize('kind',['angular','react','vue','svelte','vanilla','next','nuxt'])
def test_shared_layout_assets(tmp_path,kind):
    frontend(tmp_path,kind)
    public=tmp_path/'frontend/public'
    layout=(public/'mss-layout.js').read_text()
    assert all(name in layout for name in ['mss-stat','mss-tabs','mss-accordion','mss-alert','mss-skeleton','enhanceLayout'])
    assert "enhanceLayout" in (public/'mss-workspace.js').read_text()
