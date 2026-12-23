from pyweb.database_transaction_callback_safety import *
from sqlalchemy import create_engine
from types import SimpleNamespace
import pytest
@pytest.fixture
def db():
    e=create_engine("sqlite://")
    with e.begin() as c: c.exec_driver_sql("CREATE TABLE items (id INTEGER)")
    yield SimpleNamespace(engine=e)
    e.dispose()

def test_transaction_probe(db):
    assert transaction_probe(db,lambda c:c.exec_driver_sql("SELECT 1").scalar_one())==1

def test_transaction_probe_scalar(db):
    assert transaction_probe_scalar(db,__import__("sqlalchemy").select(1))==1

def test_transaction_probe_rows(db):
    assert len(transaction_probe_rows(db,__import__("sqlalchemy").select(1)))==1

def test_transaction_probe_batch(db):
    assert transaction_probe_batch(db,[lambda c:1,lambda c:2])==(1,2)

def test_transaction_probe_assert(db):
    assert transaction_probe_assert(db,lambda c:1,lambda v:v==1)==1

def test_transaction_probe_expected_error(db):
    assert transaction_probe_expected_error(db,lambda c:(_ for _ in ()).throw(ValueError()),ValueError)

def test_transaction_probe_roundtrip(db):
    assert transaction_probe_roundtrip(db,lambda c:c.exec_driver_sql("INSERT INTO items VALUES (1)").rowcount,lambda c:c.exec_driver_sql("SELECT count(*) FROM items").scalar_one())==1

def test_transaction_probe_rollback_report(db):
    assert transaction_probe_rollback_report(db,lambda c:c.exec_driver_sql("INSERT INTO items VALUES (1)").rowcount,lambda c:c.exec_driver_sql("SELECT count(*) FROM items").scalar_one())["restored"]

def test_transaction_probe_require_rollback(db):
    assert transaction_probe_require_rollback(db,lambda c:c.exec_driver_sql("INSERT INTO items VALUES (1)").rowcount,lambda c:c.exec_driver_sql("SELECT count(*) FROM items").scalar_one())["during"]==1

def test_transaction_probe_authorized(db):
    assert transaction_probe_authorized(db,lambda c:1,actor="u",authorize=lambda a:True)==1
