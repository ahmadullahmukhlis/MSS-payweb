import pytest
from pyweb.database_health import *
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
@pytest.fixture
def db():
    engine=create_engine("sqlite://")
    try:yield engine
    finally:engine.dispose()
@pytest.fixture
def session(db):
    with Session(db) as s:yield s

def test_dialect_name(db):
    assert dialect_name(db)=='sqlite'

def test_driver_name(db):
    assert driver_name(db)=='pysqlite'

def test_connection_probe(db):
    assert connection_probe(db)

def test_probe_latency_ms(db):
    assert probe_latency_ms(db)['elapsed_ms']>=0

def test_safe_probe(db):
    assert safe_probe(db)['ok']

def test_pool_snapshot(db):
    assert 'type' in pool_snapshot(db)

def test_transaction_active(session):
    assert not transaction_active(session)

def test_nested_active(session):
    assert not nested_active(session)

def test_pending_counts(session):
    assert pending_counts(session)=={'new':0,'dirty':0,'deleted':0}

def test_identity_count(session):
    assert identity_count(session)==0

def test_database_features(db):
    assert 'insert_returning' in database_features(db)

def test_health_report(db):
    assert health_report(db)['connection']['ok']
