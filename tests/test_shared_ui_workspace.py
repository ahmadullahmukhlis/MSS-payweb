import pytest
from pyweb.scaffold import frontend
@pytest.mark.parametrize('kind',['angular','react','vue','svelte','vanilla','next','nuxt'])
def test_workspace_assets(tmp_path,kind):
    frontend(tmp_path,kind)
    public=tmp_path/'frontend/public'
    assert (public/'mss-logo.png').read_bytes().startswith(b'\x89PNG')
    code=(public/'mss-workspace.js').read_text()
    assert "import './mss-ui.js'" in code
    assert 'mss-workspace' in code
    ui=(public/'mss-ui.js').read_text()
    assert all(tag in ui for tag in ['mss-form','mss-table','mss-dialog','mss-toast'])
    assert 'customElements.define(tag,cls)' in ui
    assert "el('mss-form')" in (public/'pages/auth/auth-form.js').read_text()
    assert "el('mss-table')" in (public/'pages/dashboard/account-table.js').read_text()
    assert "el('mss-toast')" in (public/'layouts/main-layout.js').read_text()
    assert (public/'mss-workspace.css').exists()
