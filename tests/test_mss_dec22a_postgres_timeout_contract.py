from pyweb import database_session_timeout_policy as m
from types import SimpleNamespace
import pytest
class Session:
    def __init__(self): self.calls=[];self.values={'statement_timeout':'0','lock_timeout':'0','idle_in_transaction_session_timeout':'0'}
    def in_transaction(self): return True
    def get_bind(self): return SimpleNamespace(dialect=SimpleNamespace(name='postgresql'))
    def execute(self,stmt,params=None):
        sql=str(stmt);self.calls.append(sql)
        if 'set_config' in sql:
            key=sql.split("'")[1];self.values[key]=params['duration']
        else: return SimpleNamespace(scalar_one=lambda:self.values[sql.split("'")[1]])

def test_parse_timeout_milliseconds():
    assert m.parse_timeout_milliseconds('2min')==120000

def test_timeout_setting_name():
    assert m.timeout_setting_name('lock')=='lock_timeout'

def test_timeout_current():
    assert m.timeout_current(Session(),'statement')==0

def test_timeout_set_local():
    assert m.timeout_set_local(Session(),'lock',0)==0

def test_timeout_snapshot():
    assert m.timeout_snapshot(Session())=={'statement':0,'lock':0,'idle':0}

def test_timeout_validate_document():
    assert m.timeout_validate_document({'lock':0})=={'lock':0}

def test_timeout_apply_document():
    assert m.timeout_apply_document(Session(),{'lock':25})=={'lock':25}

def test_timeout_require_policy():
    assert m.timeout_require_policy(Session(),{'lock':0})['lock']==0

def test_timeout_policy_delta():
    assert m.timeout_policy_delta({'lock':0},{'lock':10})=={'lock':(0,10)}

def test_timeout_restrict():
    assert m.timeout_restrict(Session(),{'lock':10})=={'lock':10}

def test_expansion_denied():
    s=Session();m.timeout_set_local(s,'lock',10)
    with pytest.raises(ValueError): m.timeout_restrict(s,{'lock':0})
