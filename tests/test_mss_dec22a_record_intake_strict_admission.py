from pyweb import validation_record_intake as m
import pytest
p={'required':['id'],'allowed':['id','name'],'identity':'id'}
rows=[{'id':1,'name':'a'},{'id':2}]

def test_intake_policy():
    assert m.intake_policy(**p)['identity']=='id'

def test_intake_strict():
    assert m.intake_strict(rows,**p)==rows

def test_intake_strict_types():
    assert m.intake_strict_types(rows,types={'id':int},**p)==rows

def test_intake_require_exact_ids():
    assert m.intake_require_exact_ids(rows,[1,2],**p)==rows

def test_intake_require_fields():
    assert m.intake_require_fields(rows,['id'],**p)==rows

def test_intake_authorized():
    assert m.intake_authorized(rows,actor='a',authorize=lambda *v:True,**p)==rows

def test_intake_checked_transform():
    assert m.intake_checked_transform(rows,lambda v:{**v,'name':'b'},**p)[1]['name']=='b'

def test_intake_identity_report():
    assert m.intake_identity_report(rows,**p)['integer_ids']==2

def test_intake_transaction():
    assert _transaction()==2

def test_intake_require_predicate():
    assert m.intake_require_predicate(rows,lambda r:r['id']>0,**p)==rows

def _transaction():
    from contextlib import contextmanager
    class DB:
        @contextmanager
        def transaction(self): yield []
    return m.intake_transaction(DB(),rows,lambda s,r:s.append(r),**p)
def test_truthy_not_boolean():
    with pytest.raises(ValueError): m.intake_strict(rows,validators={'id':lambda v:1},**p)
