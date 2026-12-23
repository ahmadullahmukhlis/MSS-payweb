import pytest
from pyweb.scaffold import frontend
@pytest.mark.parametrize('kind',['angular','react','vue','svelte','vanilla','next','nuxt'])
def test_extra_widgets(tmp_path,kind):
    frontend(tmp_path,kind)
    public=tmp_path/'frontend/public'
    code=(public/'mss-extras.js').read_text()
    assert all(tag in code for tag in ['mss-date-range','mss-autocomplete','mss-file-preview','mss-wizard','mss-chart','mss-reorder'])
    assert 'componentGallery' in (public/'mss-workspace.js').read_text()
