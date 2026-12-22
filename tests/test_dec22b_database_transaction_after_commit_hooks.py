import pytest
from contextlib import nullcontext
from pyweb.database_transaction_after_commit_hooks import *
def fail():raise ValueError()
E=[("a",lambda:1),("b",fail)]
class DB:
    def transaction(self):return nullcontext(1)
def test_entries():assert len(commit_callback_entries(E))==2
def test_plan():assert commit_callback_plan(E)==("a","b")
def test_run():assert commit_callback_run(E)["b"]=={"ok":False,"error":"ValueError"}
def test_summary():assert commit_callback_summary(commit_callback_run(E))["completed"]==("a",)
def test_require():
    with pytest.raises(RuntimeError):commit_callback_require(commit_callback_run(E))
def test_transaction():assert commit_callback_transaction(DB(),lambda s:s,E)["result"]==1
def test_auth():
    with pytest.raises(PermissionError):commit_callback_authorize(E,actor=None,authorize=lambda *_:True)
def test_authorized():assert commit_callback_authorized_transaction(DB(),lambda s:s,E,actor=1,authorize=lambda *_:True)["committed"]
def test_retry():assert commit_callback_retry_plan(E,commit_callback_run(E))[0][0]=="b"
def test_report():assert commit_callback_transaction_report(commit_callback_transaction(DB(),lambda s:s,E))["failed"]==("b",)
