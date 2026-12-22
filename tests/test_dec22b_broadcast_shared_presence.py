import pytest
from types import SimpleNamespace as N
from contextlib import nullcontext
from pyweb.broadcast_shared_presence import *
class S:
    def execute(self,*a):return N(all=lambda:[("a",20)],rowcount=1)
    def begin_nested(self):return nullcontext()
class DB:
    def transaction(self):return nullcontext(S())
P=Presence(DB(),lambda *_:True,clock=lambda:10)
def inv():return presence_connection_inventory(P,1,"c","u")
def test_selection():assert presence_connection_selection(P,"c","u",["a"])==("a",)
def test_inventory():assert inv()["connections"][0]["active"]
def test_counts():assert presence_connection_counts(inv())["active"]==1
def test_renew():assert presence_renew_batch(P,1,"c","u",["a"])==1
def test_leave():assert presence_leave_batch(P,1,"c","u",["a"],confirmed=True)==1
def test_active():assert presence_active_connections(inv())==("a",)
def test_expiring():assert presence_expiring_connections(inv(),now=10,within=10)==("a",)
def test_changes():assert presence_connection_changes(inv(),inv())["changed"]==()
def test_report():assert presence_connection_report(P,1,"c","u")["total"]==1
def test_capacity():
    with pytest.raises(RuntimeError):presence_require_capacity(inv(),1)
