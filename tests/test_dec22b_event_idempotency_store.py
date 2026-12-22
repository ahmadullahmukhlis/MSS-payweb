import pytest
from contextlib import nullcontext
from types import SimpleNamespace as N
from pyweb.event_idempotency_store import *
E=[("a",1)]
class S:
    def execute(self,*a):return N(all=lambda:[("a",1)])
class DB:
    def transaction(self):return nullcontext(S())
class Store:
    db=DB()
    def claim(self,*a):return True
s=Store()
def test_entries():assert receipt_batch_entries("c",E)=={"a":1}
def test_process():assert receipt_batch_process(s,"c",E,lambda _,k:k)["a"]["result"]=="a"
def test_auth():
    with pytest.raises(PermissionError):receipt_batch_authorized(s,"c",E,str,actor=None,authorize=lambda *_:True)
def test_report():assert receipt_batch_report({"a":{"processed":False}})["duplicates"]==("a",)
def test_lookup():assert receipt_batch_lookup(s,"c",E)=={"a":1}
def test_verify():assert receipt_batch_verify(s,"c",[("a",2)])["changed"]==("a",)
def test_require():assert receipt_batch_require(s,"c",E)=={"missing":(),"changed":()}
def test_digest():assert len(receipt_batch_digest("c",E))==64
def test_confirm():assert receipt_batch_confirm("c",E,receipt_batch_digest("c",E))=={"a":1}
def test_service():assert receipt_batch_service(s,"c",lambda *_:1)(E)["a"]["processed"]
