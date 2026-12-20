import pytest
from pyweb import database_multi_connection_registry as m
from types import SimpleNamespace
from unittest.mock import patch
from contextlib import contextmanager
class FakeDB:
    def __init__(self,url):
        self.url=url
        self.engine=SimpleNamespace(dialect=SimpleNamespace(name="sqlite"),dispose=lambda:None)
    @contextmanager
    def transaction(self):yield self
def registry():
    with patch.object(m,"Database",FakeDB):return m.Connections({"default":"sqlite://","report":"sqlite://"})

def test_names():
    assert registry().names()==("default","report")

def test_has():
    assert registry().has("report")

def test_default_name():
    assert registry().default_name()=="default"

def test_require_connections():
    with pytest.raises(KeyError):
        registry().require_connections(["missing"])

def test_missing_connections():
    assert registry().missing_connections(["report","other"])==("other",)

def test_dialects():
    assert registry().dialects()["report"]=="sqlite"

def test_by_dialect():
    assert registry().by_dialect("sqlite")==("default","report")

def test_connection_report():
    assert registry().connection_report()["default"]=="default"

def test_run_transaction():
    assert registry().run_transaction(lambda db:db.url,name="report")=="sqlite://"

def test_probe_connections():
    assert registry().probe_connections(lambda db:db.url=="sqlite://")=={"default":True,"report":True}
