import pytest
from pyweb.scaffold import frontend
@pytest.mark.parametrize('kind',['angular','react','vue','svelte','vanilla','next','nuxt'])
def test_workspace_assets(tmp_path,kind):
    frontend(tmp_path,kind)
    public=tmp_path/'frontend/public'
    assert (public/'mss-logo.png').read_bytes().startswith(b'\x89PNG')
    code=(public/'mss-workspace.js').read_text()
    assert all(tag in code for tag in ['mss-form','mss-table','mss-dialog','mss-toast','mss-workspace'])
    assert (public/'mss-workspace.css').exists()
