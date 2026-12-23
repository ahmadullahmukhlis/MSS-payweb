import pytest
from pyweb.scaffold import frontend
@pytest.mark.parametrize('kind',['angular','react','vue','svelte','vanilla','next','nuxt'])
def test_navigation_modules(tmp_path,kind):
    frontend(tmp_path,kind)
    public=tmp_path/'frontend/public'
    for name in ['layouts/sidebar.js','layouts/navbar.js','layouts/footer.js','core/guards/auth-guard.js','core/interceptors/http-interceptors.js','models/contracts.d.ts']:
        assert (public/name).is_file()
    assert 'guardRoute' in (public/'mss-workspace.js').read_text()
