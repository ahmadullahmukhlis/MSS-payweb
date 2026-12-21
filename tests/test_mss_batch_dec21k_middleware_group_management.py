import pytest
from pyweb.middleware_registry import MiddlewareRegistry

@pytest.fixture
def reg():
    return MiddlewareRegistry().register_many({k:lambda app: app for k in ('a','b','c')}).group('web',['a','b'])

def test_prepend_to_group(reg):
    assert reg.prepend_to_group('web','c').members('web') == ('c','a','b')

def test_append_to_group(reg):
    assert reg.append_to_group('web','c').members('web') == ('a','b','c')

def test_remove_group_members(reg):
    assert reg.remove_group_members('web','a').members('web') == ('b',)

def test_insert_before(reg):
    assert reg.insert_before('web','b','c').members('web') == ('a','c','b')

def test_insert_after(reg):
    assert reg.insert_after('web','a','c').members('web') == ('a','c','b')

def test_replace_member(reg):
    assert reg.replace_member('web','a','c').members('web') == ('c','b')

def test_group_contains(reg):
    assert reg.group('nested',['web']).group_contains('nested','a') is True

def test_group_size(reg):
    assert reg.group_size('web') == 2

def test_expanded_catalog(reg):
    assert reg.group('nested',['web','c']).expanded_catalog()['nested'] == ('a','b','c')

def test_groups_containing(reg):
    assert reg.group('nested',['web']).groups_containing('b') == ('web','nested')

def test_invalid_mutations_roll_back(reg):
    with pytest.raises(ValueError):
        reg.append_to_group('web','web')
    assert reg.members('web') == ('a','b')
    with pytest.raises(ValueError):
        reg.remove_group_members('web','a','b')
    assert reg.members('web') == ('a','b')
