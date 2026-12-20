import pytest
from pyweb import database_migration_transaction_lock as m
from types import SimpleNamespace
from unittest.mock import patch
from contextlib import nullcontext
def db(acquired=True):
    s=SimpleNamespace(scalar=lambda *a:acquired)
    return SimpleNamespace(engine=SimpleNamespace(dialect=SimpleNamespace(name="postgresql")),transaction=lambda:nullcontext(s))

def test_validate_lock_name():
    with pytest.raises(ValueError):m.validate_lock_name("a b")

def test_lock_identity():
    assert m.lock_identity("app","schema")==m.lock_identity("app","schema")

def test_lock_plan():
    with pytest.raises(ValueError):m.lock_plan("app",["schema","schema"])

def test_named_migration_lock():
    with m.named_migration_lock(db(),"app","schema") as s:assert s is not None

def test_migration_locks():
    with m.migration_locks(db(),"app",["a","b"]) as s:assert s is not None

def test_execute_locked():
    assert m.execute_locked(db(),"app","schema",lambda s:42)==42

def test_validate_steps():
    with pytest.raises(ValueError):m.validate_steps([("a",None)])

def test_execute_steps():
    assert m.execute_steps(db(),"app",[("a",lambda s:1),("b",lambda s:2)])==(("a",1),("b",2))

def test_lock_plan_report():
    assert m.lock_plan_report("app",["schema"])["count"]==1

def test_require_lock_separation():
    with pytest.raises(ValueError):m.require_lock_separation("app",{"a":["schema"],"b":["schema"]})
