from pyweb import validation_record_intake as m
import pytest
p=dict(required=['id'],allowed=['id','value'],identity='id')
rows=[{'id':1,'value':2},{'id':2,'value':3}]

def test_intake_select():
    assert m.intake_select(rows,[2],**p)==[rows[1]]

def test_intake_missing():
    assert m.intake_missing(rows,[2,3],**p)==(3,)

def test_intake_require_ids():
    assert m.intake_require_ids(rows,[1],**p)==rows

def test_intake_filter():
    assert m.intake_filter(rows,lambda r:r['value']>2,**p)==[rows[1]]

def test_intake_field_counts():
    assert m.intake_field_counts(rows,**p)=={'id':2,'value':2}

def test_intake_field_missing():
    assert m.intake_field_missing([{'id':1}], 'value',**p)==(1,)

def test_intake_merge_disjoint():
    assert m.intake_merge_disjoint(rows[:1],rows[1:],**p)==rows

def test_intake_require_unchanged():
    assert m.intake_require_unchanged(rows,rows,**p)

def test_intake_partition():
    assert m.intake_partition(rows,lambda r:r['id']==1,**p)['rejected']==[rows[1]]

def test_intake_require_count():
    assert m.intake_require_count(rows,minimum=2,**p)==rows
