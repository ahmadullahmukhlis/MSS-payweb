import pytest
from pyweb.inertia_head import PageHead
@pytest.fixture
def h():return PageHead('Home','Description',('/app.js','/vendor.js'))

def test_preload_count(h):
    assert h.preload_count()==2

def test_has_preload(h):
    assert h.has_preload('/app.js')

def test_remove_preloads(h):
    assert h.remove_preloads('/app.js').module_preloads==('/vendor.js',)

def test_select_preloads(h):
    assert h.select_preloads(['/vendor.js']).preload_count()==1

def test_without_title(h):
    assert h.without_title().title==''

def test_without_description(h):
    assert h.without_description().description==''

def test_render_size(h):
    assert h.render_size()==len(str(h.render()).encode())

def test_require_budget(h):
    with pytest.raises(ValueError):h.require_budget(1)

def test_digest(h):
    assert len(h.digest())==64

def test_difference(h):
    assert h.difference(h.with_title('Other'))['title_changed']
