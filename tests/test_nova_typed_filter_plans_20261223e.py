import pytest
from pyweb import nova_filters as m
from unittest.mock import Mock
@pytest.fixture
def catalog():return {'name':str,'active':bool,'amount':int,'deleted':type(None)}

def test_filter_catalog(catalog):
    assert m.filter_catalog(catalog)==catalog

def test_validate_filter_values(catalog):
    with pytest.raises(ValueError):m.validate_filter_values({'amount':True},catalog)

def test_parse_filter_parameters(catalog):
    assert m.parse_filter_parameters({'amount':'2','active':'false','deleted':'null'},catalog)=={'amount':2,'active':False,'deleted':None}

def test_filter_parameter_document(catalog):
    assert m.filter_parameter_document({'active':False},catalog)=={'active':'false'}

def test_merge_filters(catalog):
    with pytest.raises(ValueError):m.merge_filters({'amount':1},{'amount':2},catalog)

def test_filtered_page_parameters(catalog):
    with pytest.raises(ValueError):m.filtered_page_parameters(None,None,'x',{'active':'yes'},allowed=catalog)

def test_validate_filtered_page(catalog):
    assert m.validate_filtered_page({'data':[],'next_after':None})['data']==[]

def test_filtered_pages(catalog):
    with pytest.raises(ValueError):list(m.filtered_pages(None,None,'x',{},allowed=catalog,max_pages=0))

def test_collect_filtered_pages(catalog):
    assert m.collect_filtered_pages([{'data':[{'id':1,'fields':{}}],'next_after':None}])['complete']

def test_filtered_resource_report(catalog):
    with pytest.raises(ValueError):m.filtered_resource_report(None,None,'x',{},allowed=catalog,max_pages=0)
