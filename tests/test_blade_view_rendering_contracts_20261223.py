import pytest
from pyweb.blade_views import ComponentViews
from pyweb.blade_components import Components
@pytest.fixture
def v(tmp_path):
    (tmp_path/'home.html').write_text('Hello {{ name }}')
    return ComponentViews(tmp_path,Components())

def test_validate_name(v):
    assert v.validate_name('home.html')=='home.html'
    with pytest.raises(ValueError):v.validate_name('../home.html')

def test_exists(v):
    assert v.exists('home.html') and not v.exists('missing.html')

def test_names(v):
    assert v.names()==('home.html',)

def test_source(v):
    assert v.source('home.html')=='Hello {{ name }}'

def test_variables(v):
    assert v.variables('home.html')==('name',)

def test_missing_variables(v):
    assert v.missing_variables('home.html',{})==('name',)

def test_render_checked(v):
    assert v.render_checked('home.html',name='A').body==b'Hello A'

def test_render_bounded(v):
    with pytest.raises(ValueError):v.render_bounded('home.html',max_bytes=2,name='A')

def test_render_status(v):
    assert v.render_status('home.html',status=404,name='A').status_code==404

def test_catalog(v):
    assert v.catalog()['home.html']['variables']==('name',)
