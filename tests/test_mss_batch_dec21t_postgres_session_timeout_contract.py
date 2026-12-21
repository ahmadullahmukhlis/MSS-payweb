from pyweb import database_session_timeout_policy as m
from types import SimpleNamespace
import pytest
class Session:
    def __init__(self,dialect='postgresql',active=True): self.dialect=dialect;self.active=active;self.calls=[]
    def in_transaction(self): return self.active
    def get_bind(self): return SimpleNamespace(dialect=SimpleNamespace(name=self.dialect))
    def execute(self,statement,params=None):
        self.calls.append((str(statement),params))
        return SimpleNamespace(scalar_one=lambda:'250ms')

def test_validate_timeout():
    assert m.validate_timeout(250)==250

def test_timeout_from_seconds():
    assert m.timeout_from_seconds('0.25')==250

def test_timeout_supported():
    assert not m.timeout_supported(Session('sqlite'))

def test_require_timeout_session():
    assert m.require_timeout_session(Session()).active

def test_set_lock_timeout():
    assert _set(m.set_lock_timeout,'lock_timeout')

def test_set_idle_transaction_timeout():
    assert _set(m.set_idle_transaction_timeout,'idle_in_transaction_session_timeout')

def test_read_statement_timeout():
    assert m.read_statement_timeout(Session())=='250ms'

def test_read_lock_timeout():
    assert m.read_lock_timeout(Session())=='250ms'

def test_apply_timeout_policy():
    assert m.apply_timeout_policy(Session(),statement=250,lock=100)=={'statement':250,'lock':100}

def test_timeout_policy_report():
    assert m.timeout_policy_report(Session())=={'statement':'250ms','lock':'250ms','idle':'250ms'}

def _set(fn,name):
    s=Session();fn(s,250)
    return name in s.calls[0][0] and s.calls[0][1]=={'duration':'250ms'}

def test_preflight():
    s=Session()
    with pytest.raises(ValueError): m.apply_timeout_policy(s,statement=250,lock=-1)
    assert not s.calls
