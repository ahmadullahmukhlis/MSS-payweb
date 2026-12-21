import pytest
from contextlib import contextmanager
from types import SimpleNamespace as N
from pyweb import database_transaction_lock_timeout as l
class S:
    value="0";is_active=True
    def in_transaction(self): return True
    def get_bind(self): return N(dialect=N(name="postgresql"))
    def execute(self,stmt,params=None):
        if params: self.value=params["duration"]
        return N(scalar_one=lambda:self.value)
class D:
    engine=N(dialect=N(name="postgresql"))
    @contextmanager
    def transaction(self): yield S()
def test_ms(): assert l.timeout_milliseconds("2s")==2000
def test_supported(): assert l.lock_timeout_supported(D())
def test_require():
    s=S();assert l.require_lock_transaction(s) is s
def test_current(): assert l.lock_timeout_current(S())==0
def test_set():
    s=S();assert l.lock_timeout_set(s,"1s")==1000 and s.value=="1000ms"
def test_reset():
    s=S();l.lock_timeout_set(s,10);assert l.lock_timeout_reset(s)==0
def test_report(): assert l.lock_timeout_report(S())=={"milliseconds":0,"enabled":False}
def test_scope():
    s=S()
    with l.lock_timeout_scope(s,100): assert l.lock_timeout_current(s)==100
    assert l.lock_timeout_current(s)==0
def test_run(): assert l.lock_timeout_run(D(),25,l.lock_timeout_current)==25
def test_dependency():
    g=l.lock_timeout_dependency(D(),30)();assert l.lock_timeout_current(next(g))==30;g.close()
