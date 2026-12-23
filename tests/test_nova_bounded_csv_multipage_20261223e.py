import pytest
from pyweb import nova_csv_export as m
from types import SimpleNamespace
from unittest.mock import Mock
@pytest.fixture
def service():
    s=Mock(spec=m.AdminResources);s.resources={'items':SimpleNamespace(fields=('title','price'),authorize=lambda user,action:True)}
    s.page.side_effect=lambda user,name,after,limit:{'data':[{'id':after+1,'fields':{'title':'=bad','price':2}}],'next_after':after+1 if after==0 else None}
    return s

def test_csv_export_budget(service):
    with pytest.raises(ValueError):m.csv_export_budget(max_pages=0)

def test_csv_export_fields(service):
    assert m.csv_export_fields(service,1,'items',['title'])==('title',)

def test_csv_export_header(service):
    assert m.csv_export_header(('title',))==('record_id','title')

def test_csv_export_row(service):
    assert m.csv_export_row({'id':1,'fields':{'title':'=x'}},('title',))==(1,"'=x")

def test_csv_encode_row(service):
    assert m.csv_encode_row(('a','b'))==b'a,b\r\n'

def test_csv_export_page_rows(service):
    assert m.csv_export_page_rows(service,1,'items')['next_after']==1

def test_export_pages(service):
    assert m.export_pages(service,1,'items')['rows']==2

def test_export_selected_fields(service):
    assert b'price' not in m.export_selected_fields(service,1,'items',['title'])['content']

def test_export_metadata(service):
    assert m.export_metadata(m.export_pages(service,1,'items'))['complete']

def test_require_complete_export(service):
    with pytest.raises(RuntimeError):m.require_complete_export(service,1,'items',max_pages=1)
