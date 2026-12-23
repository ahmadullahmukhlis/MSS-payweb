import pytest
from pyweb.scout_settings import *
@pytest.fixture
def fields():return {'title','category','price'}

def test_setting_fields(fields):
    assert setting_fields(fields,['title'])==('title',)

def test_settings_document(fields):
    assert settings_document(fields,searchable=['title'])['searchableAttributes']==['title']

def test_settings_parse(fields):
    d=settings_document(fields,searchable=['title'])
    assert settings_parse(fields,d)==d

def test_settings_diff(fields):
    a=settings_document(fields,searchable=['title'])
    b=settings_document(fields,searchable=['title','category'])
    assert settings_diff(fields,a,b)['searchableAttributes']['added']==('category',)

def test_settings_digest(fields):
    assert len(settings_digest(fields,settings_document(fields,searchable=['title'])))==64

def test_settings_verify(fields):
    d=settings_document(fields,searchable=['title'])
    assert settings_verify(fields,d,settings_digest(fields,d))

def test_settings_search_order(fields):
    d=settings_document(fields,searchable=['title','category'])
    assert settings_search_order(fields,d,['category','title'])['searchableAttributes'][0]=='category'

def test_settings_missing(fields):
    assert settings_missing(fields,settings_document(fields,searchable=['title']))==('category','price')

def test_settings_plan(fields):
    a=settings_document(fields,searchable=['title'])
    assert settings_plan(fields,a,a)['expected']==settings_plan(fields,a,a)['target']

def test_configure_confirmed(fields):
    with pytest.raises(TypeError):configure_confirmed(None,None,None,document={},expected='x')
