import pytest
from pyweb import database_connection_readiness_matrix as m
from pyweb.database import Database
@pytest.fixture
def registry():
    d=Database("sqlite://")
    class R:
        def connection(self,n):
            if n!="main": raise KeyError(n)
            return d
    yield R();d.dispose()
def test_names():
    with pytest.raises(ValueError): m.connection_names(["a","a"])
def test_policy(): assert m.readiness_policy(["a","b"],optional=["b"])["required"]==("a",)
def test_probe(registry): assert m.probe_connection(registry,"main")["ready"]
def test_probes(registry): assert not m.probe_connections(registry,["missing"])["missing"]["ready"]
def test_limits():
    with pytest.raises(ValueError): m.readiness_thresholds(m.readiness_policy(["a"]),{"b":10})
def test_eval(): assert not m.readiness_evaluate(m.readiness_policy(["a"]),{"a":{"ready":True,"elapsed_ms":10}},{"a":5})["ready"]
def test_report(registry): assert m.readiness_probe_report(registry,["main","missing"],optional=["missing"])["ready"]
def test_unavailable(): assert m.readiness_unavailable({"connections":{"a":{"ready":False}}})==("a",)
def test_require():
    with pytest.raises(RuntimeError): m.readiness_require({"ready":False})
def test_response(): assert m.readiness_response({"ready":False,"connections":{}}).status_code==503
