import pytest
from pyweb.mongo_nested_query import *
@pytest.fixture
def allowed():return {'profile.age':int,'profile.name':str,'active':bool}

def test_nested_path_catalog(allowed):
    assert nested_path_catalog(allowed)==allowed

def test_nested_filter_value(allowed):
    with pytest.raises(ValueError):nested_filter_value(allowed,'profile.age',True)

def test_nested_filter_document(allowed):
    assert nested_filter_document({'active':True},allowed=allowed)=={'active':True}

def test_nested_filter_merge(allowed):
    with pytest.raises(ValueError):nested_filter_merge({'active':True},{'active':False},allowed=allowed)

def test_nested_filter_select(allowed):
    assert nested_filter_select({'active':True},['active'],allowed=allowed)=={'active':True}

def test_nested_filter_predicate(allowed):
    assert nested_filter_predicate({'active':True},allowed=allowed)=={'document.active':{'$eq':True}}

def test_nested_pages(allowed):
    with pytest.raises(ValueError):list(nested_pages(None,{},allowed=allowed,max_pages=0))

def test_nested_collect(allowed):
    with pytest.raises(TypeError):nested_collect(None,{},allowed=allowed)

def test_nested_first(allowed):
    with pytest.raises(TypeError):nested_first(None,{},allowed=allowed)

def test_nested_exists(allowed):
    with pytest.raises(TypeError):nested_exists(None,{},allowed=allowed)
