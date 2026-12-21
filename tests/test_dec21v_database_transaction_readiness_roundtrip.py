import pytest
from contextlib import contextmanager
from pyweb.database_transaction_readiness_roundtrip import *
class DB:
    def __init__(self,ok=True):self.ok=ok
    @contextmanager
    def transaction(self):yield self
    def scalar(self,query):
        if not self.ok:raise RuntimeError("private")
        return 1
def test_limit():
    with pytest.raises(ValueError):readiness_attempt_limit(6)
def test_probe():assert readiness_probe(DB())["ready"]
def test_attempts():assert len(readiness_attempts(DB(False),attempts=2))==2
def test_summary():assert readiness_summary([])["ready"] is False
def test_report():assert readiness_report(DB(False))["errors"]==("RuntimeError",)
def test_require():
    with pytest.raises(RuntimeError):readiness_require(DB(False))
def test_connections():assert readiness_connections({"a":DB()})["a"]["ready"]
def test_failures():assert readiness_failures({"a":{"ready":False}})==("a",)
def test_require_connections():
    with pytest.raises(RuntimeError):readiness_require_connections({"a":DB(False)})
def test_health():assert readiness_health_payload({"a":DB(),"b":DB(False)})=={"ready":False,"connections":{"a":True,"b":False}}
