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
    assert 'passwordRecovery: true' in config
    workspace=(p/'mss-workspace.js').read_text()
    layout=(p/'layouts/main-layout.js').read_text()
    assert 'createLayout(' in workspace
    assert 'if(uiConfig.multilingual)brand.append(localeControl(onLocaleChange))' in layout
    # Recovery remains capability-gated, even when enabled in starter settings.
    assert "request('/auth/password/status')" in workspace
    assert 'this.#recoveryEnabled=result?.enabled===true' in workspace
    assert "if(this.#recoveryEnabled)" in workspace
