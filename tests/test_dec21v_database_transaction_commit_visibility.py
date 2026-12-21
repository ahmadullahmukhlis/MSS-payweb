import pytest
from contextlib import contextmanager
from pyweb.database_transaction_commit_visibility import *
class DB:
    def __init__(self):self.value=0
    @contextmanager
    def transaction(self):
        state={"v":self.value}
        yield state
        self.value=state["v"]
def read(s):return s["v"]
def write(s):s["v"]=1
def test_compare():
    with pytest.raises(AssertionError):visibility_compare(1,2)
def test_read():assert visibility_read(DB(),read)==0
def test_snapshot():assert visibility_snapshot(DB(),{"a":read})=={"a":0}
def test_require():assert visibility_require_snapshot(DB(),{"a":read},{"a":0})=={"a":0}
def test_commit():assert visibility_commit(DB(),write,read,expected=1)==1
def test_rollback():assert visibility_rollback(DB(),write,read,expected=0)==0
def test_unchanged():assert visibility_unchanged(DB(),write,read)==0
def test_sequence():assert visibility_commit_sequence(DB(),[write,lambda s:s.update(v=2)],read,expected=2)==2
def test_transition():assert visibility_transition(DB(),write,read)=={"before":0,"after":1}
def test_required():assert visibility_require_transition(DB(),write,read,before=0,after=1)==1
