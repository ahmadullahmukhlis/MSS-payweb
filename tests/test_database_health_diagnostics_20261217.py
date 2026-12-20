import pytest
from pyweb import database_health as m
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
@pytest.fixture
def db():
    engine=create_engine("sqlite://")
    try:yield engine
    finally:engine.dispose()

def test_connection_ready(db):
    assert m.connection_ready(db)

def test_session_clean(db):
    with Session(db) as s:assert m.session_clean(s)

def test_session_report(db):
    with Session(db) as s:assert m.session_report(s)["active"] is False

def test_require_clean_session(db):
    with Session(db) as s:assert m.require_clean_session(s) is s

def test_pool_utilization(db):
    assert m.pool_utilization(db) is None

def test_supports_features(db):
    assert m.supports_features(db,"insert_returning")==m.database_features(db)["insert_returning"]

def test_missing_features(db):
    assert m.missing_features(db,[])==()

def test_required_tables_ready(db):
    assert not m.required_tables_ready(db,["missing"])

def test_readiness_report(db):
    assert m.readiness_report(db)["ready"]

def test_database_identity(db):
    assert m.database_identity(db)["dialect"]=="sqlite"
