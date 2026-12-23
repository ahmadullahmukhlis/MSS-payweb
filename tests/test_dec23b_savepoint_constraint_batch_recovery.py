from pyweb.database_savepoint_constraint_recovery import *
import pytest
from sqlalchemy import create_engine,text
from sqlalchemy.orm import Session
@pytest.fixture
def session():
    e=create_engine("sqlite://")
    with e.begin() as c: c.execute(text("CREATE TABLE item (id INTEGER PRIMARY KEY)"))
    with Session(e) as s, s.begin(): yield s
    e.dispose()
def insert(s,i): return s.execute(text("INSERT INTO item VALUES (:i)"),{"i":i}).rowcount

def test_integrity_code(session):
    assert integrity_code(Exception()) is None

def test_is_unique_violation(session):
    assert not is_unique_violation(Exception())

def test_is_foreign_key_violation(session):
    assert not is_foreign_key_violation(Exception())

def test_is_notnull_violation(session):
    assert not is_notnull_violation(Exception())

def test_is_check_violation(session):
    assert not is_check_violation(Exception())

def test_attempt_unique_insert(session):
    assert attempt_unique_insert(session,lambda s:insert(s,1))==(True,1) and attempt_unique_insert(session,lambda s:insert(s,1))==(False,None)

def test_attempt_insert_batch(session):
    assert attempt_insert_batch(session,[lambda s:insert(s,1),lambda s:insert(s,1)])==((True,1),(False,None))

def test_attempt_insert_report(session):
    assert attempt_insert_report(session,[lambda s:insert(s,1)])["inserted"]==1

def test_insert_or_existing(session):
    assert insert(session,1)==1 and insert_or_existing(session,lambda s:insert(s,1),lambda s:1)=={"created":False,"value":1}

def test_attempt_insert_values(session):
    assert attempt_insert_values(session,[1,2],insert)==((True,1),(True,1))
