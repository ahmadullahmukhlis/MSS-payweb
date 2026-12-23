import pytest
from pyweb.scaffold import frontend
@pytest.mark.parametrize('kind',['angular','react','vue','svelte','vanilla','next','nuxt'])
def test_export_locale_assets(tmp_path,kind):
    frontend(tmp_path,kind)
    p=tmp_path/'frontend/public'
    assert 'exportXlsx' in (p/'mss-xlsx.js').read_text()
    assert 'localeControl' in (p/'mss-locale.js').read_text()
    assert 'mss-xlsx.js' in (p/'mss-ui.js').read_text()
    assert 'mss-locale.js' in (p/'mss-workspace.js').read_text()
