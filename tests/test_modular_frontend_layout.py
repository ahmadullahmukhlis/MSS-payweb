import pytest
from pyweb.scaffold import frontend
@pytest.mark.parametrize('kind',['angular','react','vue','svelte','vanilla','next','nuxt'])
def test_modular_frontend(tmp_path,kind):
    frontend(tmp_path,kind)
    public=tmp_path/'frontend/public'
    for path in ['core/dom.js','core/services/http.js','core/controllers/auth-controller.js','routes/router.js','layouts/main-layout.js','pages/auth/auth-form.js','pages/dashboard/account-table.js']:
        assert (public/path).is_file()
    assert 'createAuthForm' in (public/'mss-workspace.js').read_text()
