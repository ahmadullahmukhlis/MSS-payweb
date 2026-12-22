import pytest
from types import SimpleNamespace as N
from contextlib import nullcontext
from pyweb.auth_session_inventory import *
C={"expired":1,"expiring":2,"later":3}
class DB:
    def transaction(self):return nullcontext(self)
    def execute(self,*a):return N(one=lambda:(1,2,3),rowcount=1)
A=N(db=DB(),current_user=lambda:{"id":1})
def test_bounds():assert session_window_bounds(10,5)==(10,15)
def test_counts():assert session_window_counts(A,1,now=10,within=5)==C
def test_auth():
    with pytest.raises(PermissionError):session_authorized_window(A,1,actor=None,authorize=lambda *_:True,clock=lambda:10,within=5)
def test_cleanup():assert session_expired_cleanup(A,1,now=10,actor=1,authorize=lambda *_:True,confirmed=True)==1
def test_report():assert session_window_report(C)["active"]==5
def test_capacity():assert session_window_capacity(C,6)==1
def test_require():
    with pytest.raises(RuntimeError):session_window_require_capacity(C,5)
def test_changes():assert session_window_changes(C,C)["total"]==0
def test_dependency():assert callable(session_window_dependency(A,clock=lambda:10,within=5))
def test_router():assert len(session_window_router(A,clock=lambda:10).routes)==1
