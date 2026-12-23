import pytest
from pyweb.scaffold import frontend
@pytest.mark.parametrize('kind',['angular','react','vue','svelte','vanilla','next','nuxt'])
def test_api_widgets_packaged(tmp_path,kind):
    frontend(tmp_path,kind)
    public=tmp_path/'frontend/public'
    assert all(s in (public/'mss-api.js').read_text() for s in ['createResource','mss-remote-table','mss-upload','mss-editor'])
    assert "import './mss-api.js'" in (public/'mss-workspace.js').read_text()
