from pyweb.database_transaction_isolation_probe import *
import pytest
from sqlalchemy import create_engine
from types import SimpleNamespace
@pytest.fixture
def db():
    e=create_engine("sqlite://")
    yield SimpleNamespace(engine=e)
    e.dispose()

def test_isolation_canonical(db):
    assert isolation_canonical(" read committed ")=="READ COMMITTED"

def test_isolation_supported(db):
    assert "SERIALIZABLE" in isolation_supported(db)

def test_isolation_available(db):
    assert isolation_available(db,"serializable")

def test_isolation_require_supported(db):
    assert isolation_require_supported(db,"serializable")=="SERIALIZABLE"

def test_isolation_report(db):
    assert isolation_report(db)["dialect"]=="sqlite"

def test_isolation_policy(db):
    assert isolation_policy(db,["serializable"])["ready"]

def test_isolation_probe_level(db):
    assert isolation_probe_level(db,"serializable")=="SERIALIZABLE"

def test_isolation_probe_all(db):
    assert "SERIALIZABLE" in isolation_probe_all(db)

def test_isolation_require_default(db):
    assert isolation_require_default(db,"serializable")=="SERIALIZABLE"

def test_isolation_compare(db):
    assert not isolation_compare(isolation_report(db),isolation_report(db))["current_changed"]
