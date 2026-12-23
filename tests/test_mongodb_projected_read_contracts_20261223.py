import pytest
from pyweb.mongo_projection import *

def test_projection_fields():
    with pytest.raises(TypeError):projection_fields(None,['name'])

def test_projection_document():
    with pytest.raises(TypeError):projection_document(None,['name'])

def test_projection_row():
    assert projection_row({'id':'a','version':1,'name':'x','secret':'s'},['name'])=={'id':'a','version':1,'name':'x'}

def test_projection_page_rows():
    assert projection_page_rows({'data':[{'id':'a'}],'next_after':None})==({'id':'a'},)

def test_projection_cursor():
    assert projection_cursor({'data':[],'next_after':None}) is None

def test_projected_pages():
    with pytest.raises(ValueError):list(projected_pages(None,[],max_pages=0))

def test_projected_collect():
    with pytest.raises(TypeError):projected_collect(None,['name'])

def test_projection_missing():
    assert projection_missing({'name':'x'},['name','age'])==('age',)

def test_projection_require():
    with pytest.raises(ValueError):projection_require({'id':'a','version':1},['name'])

def test_projected_first():
    with pytest.raises(TypeError):projected_first(None,['name'])
