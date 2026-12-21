from pyweb import ai_retrieval_document_diversity as m
import pytest
rows=[{'id':'a','document':'x','score':0.9,'text':'A'},{'id':'b','document':'x','score':0.8,'text':'B'},{'id':'c','document':'y','score':0.7,'text':'C'}]

def test_document_ids():
    assert m.document_ids(rows)==('x','y')

def test_document_selection_ids():
    assert m.document_selection_ids(rows)==('a','c')

def test_document_missing_ids():
    assert m.document_missing_ids(rows,['x','z'])==('z',)

def test_document_select():
    assert len(m.document_select(rows,['x']))==2

def test_document_quota_violations():
    assert m.document_quota_violations(rows,1)=={'x':2}

def test_document_require_quota():
    assert m.document_require_quota(rows,2)

def test_document_selection_coverage():
    assert m.document_selection_coverage(rows,['x','y'])['ready']

def test_document_require_selection():
    assert len(m.document_require_selection(rows,['x','y']))==2

def test_document_selection_digest():
    assert len(m.document_selection_digest(rows))==64

def test_document_context_report():
    assert m.document_context_report(rows)['count']==2
