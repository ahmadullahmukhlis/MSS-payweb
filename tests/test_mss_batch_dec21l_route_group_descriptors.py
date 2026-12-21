from pyweb.route_group import RouteGroup as G
from fastapi import Depends
import pytest

def fn(): return None

def test_with_prefix():
    assert G('/api').with_prefix('/admin').path('/users') == '/admin/users'

def test_with_name_prefix():
    assert G(name_prefix='api').with_name_prefix('admin').route_name('index') == 'admin.index'

def test_with_tags():
    assert G(tags=('old',)).with_tags('new','new').tags == ('new',)

def test_remove_tags():
    assert G(tags=('a','b')).remove_tags('a').tags == ('b',)

def test_replace_dependencies():
    assert G().replace_dependencies(Depends(fn)).dependencies[0].dependency is fn

def test_remove_dependencies():
    assert G(dependencies=(Depends(fn),)).remove_dependencies(fn).dependencies == ()

def test_has_tag():
    assert G(tags=('api',)).has_tag('api') is True

def test_has_dependency():
    assert G(dependencies=(Depends(fn),)).has_dependency(fn) is True

def test_relative_path():
    assert G('/api').relative_path('/api/users') == '/users'

def test_relative_name():
    assert G(name_prefix='api').relative_name('api.index') == 'index'

def test_other_group_rejected():
    with pytest.raises(ValueError): G('/api').relative_path('/apix/users')
    with pytest.raises(ValueError): G(name_prefix='api').relative_name('apix.index')
