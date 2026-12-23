import pytest
from pyweb.scaffold import frontend
@pytest.mark.parametrize('kind',['angular','react','vue','svelte','vanilla','next','nuxt'])
def test_reference_ui_assets(tmp_path,kind):
    frontend(tmp_path,kind)
    p=tmp_path/'frontend/public'
    css=(p/'mss-workspace.css').read_text()
    assert '--sidebar-expanded:216px' in css
    assert '--sidebar-collapsed:56px' in css
    assert '--topbar-height:48px' in css
    assert '#153e75' in (p/'mss-ui.css').read_text()
    assert 'mss-drawer-open' in (p/'layouts/navbar.js').read_text()
