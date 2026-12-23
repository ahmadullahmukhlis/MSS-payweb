import pytest
from pyweb.scaffold import frontend
@pytest.mark.parametrize('kind',['angular','react','vue','svelte','vanilla','next','nuxt'])
def test_opt_in_ui(tmp_path,kind):
    frontend(tmp_path,kind)
    p=tmp_path/'frontend/public'
    config=(p/'mss-config.js').read_text()
    assert 'multilingual: false' in config
    assert "defaultLocale: 'en'" in config
    assert 'componentGallery: false' in config
    assert 'passwordRecovery: false' in config
    assert 'uiConfig.multilingual' in (p/'mss-workspace.js').read_text()
