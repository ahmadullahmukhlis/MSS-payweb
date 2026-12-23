import pytest
from pyweb import api_jsonapi_document as m

def test_resource_type():
    with pytest.raises(ValueError):m.resource_type('a/b')

def test_resource_identifier():
    assert m.resource_identifier('users','1')=={'type':'users','id':'1'}

def test_resource_attributes():
    with pytest.raises(ValueError):m.resource_attributes({'secret':'x'},['name'])

def test_resource_relationship():
    assert m.resource_relationship([m.resource_identifier('users','1')])['data'][0]['id']=='1'

def test_resource_links():
    with pytest.raises(ValueError):m.resource_links({'self':'//other.example'})

def test_resource_object():
    r=m.resource_object('users','1',{'name':'A'},allowed=['name']);assert r['attributes']=={'name':'A'}

def test_resource_index():
    with pytest.raises(ValueError):m.resource_index([{'type':'users','id':'1'}]*2)

def test_resource_document():
    a=m.resource_object('posts','1',{},allowed=[],relationships={'author':m.resource_identifier('users','1')});b=m.resource_object('users','1',{},allowed=[]);assert m.resource_document(a,included=[b])['included']==[b]

def test_resource_error_document():
    assert m.resource_error_document([{'status':'422','title':'Invalid'}])['errors'][0]['status']=='422'

def test_jsonapi_response():
    assert m.jsonapi_response(m.resource_document(None)).media_type=='application/vnd.api+json'
