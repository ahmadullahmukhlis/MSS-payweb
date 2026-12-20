import sqlite3
from types import SimpleNamespace
from concurrent.futures import ThreadPoolExecutor
from threading import Event
import pytest
from sqlalchemy import event,inspect
from sqlalchemy.exc import OperationalError
from pyweb.database import Database
from pyweb.migrations import Migrator
from pyweb.migration_console import migration_failure,migration_success

@pytest.fixture
def setup(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"db.sqlite"))
    root=tmp_path/"migrations";root.mkdir()
    (root/"0001_create.py").write_text("import sqlalchemy as sa\ndef upgrade(op):op.create_table('products',sa.Column('id',sa.Integer,primary_key=True))\ndef downgrade(op):op.drop_table('products')\n")
    yield db,root,Migrator(db,root)
    db.engine.dispose()

def test_single_immediate_begin(setup):
    db,root,m=setup
    statements=[]
    @event.listens_for(db.engine,"before_cursor_execute")
    def capture(conn,cursor,statement,params,context,executemany):
        if statement.upper().startswith("BEGIN"):statements.append(statement)
    assert m.upgrade()==["0001_create.py"]
    assert statements==["BEGIN IMMEDIATE"]

def test_python_sqlite_driver_control(setup):
    db,root,m=setup
    with db.engine.connect() as c:
        raw=c.connection.driver_connection
        assert raw.isolation_level is None
        if hasattr(sqlite3,"LEGACY_TRANSACTION_CONTROL"):
            assert raw.autocommit==sqlite3.LEGACY_TRANSACTION_CONTROL
        assert not raw.in_transaction
        assert c.exec_driver_sql("PRAGMA foreign_keys").scalar()==1

def test_repeated_commands(setup):
    db,root,m=setup
    assert m.status()==[("0001_create.py",False)]
    assert m.upgrade()==["0001_create.py"]
    assert m.upgrade()==[]
    assert m.history()==["0001_create.py"]
    assert m.status()==[("0001_create.py",True)]

def test_rollback_and_reapply(setup):
    db,root,m=setup
    m.upgrade()
    assert m.rollback_steps()==["0001_create.py"]
    assert not inspect(db.engine).has_table("products")
    assert m.upgrade()==["0001_create.py"]

def test_failed_batch_is_atomic(setup):
    db,root,m=setup
    (root/"0002_bad.py").write_text("def upgrade(op):raise RuntimeError('failed')\ndef downgrade(op):pass\n")
    with pytest.raises(RuntimeError):m.upgrade()
    assert not inspect(db.engine).has_table("products")
    assert m.history()==[]
    (root/"0002_bad.py").unlink()
    assert m.upgrade()==["0001_create.py"]

def test_concurrent_runners(setup):
    db,root,m=setup
    other=Database(str(db.engine.url))
    entered=Event();release=Event();second_started=Event()
    original=m.load
    def load(path):
        module=original(path)
        real=module.upgrade
        def wait(op):
            entered.set()
            if not release.wait(3):raise RuntimeError("test synchronization timed out")
            real(op)
        module.upgrade=wait
        return module
    m.load=load
    def run_second():
        second_started.set()
        return Migrator(other,root).upgrade()
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            first=pool.submit(m.upgrade)
            try:
                assert entered.wait(3)
                second=pool.submit(run_second)
                assert second_started.wait(3)
            finally:release.set()
            assert first.result(timeout=8)==["0001_create.py"]
            assert second.result(timeout=8)==[]
    finally:other.engine.dispose()

def test_failure_does_not_leak_sql():
    err=OperationalError("SELECT secret","password",sqlite3.OperationalError("private-value"))
    message=migration_failure(err)
    assert "Migration failed" in message
    assert all(x not in message for x in ("SELECT secret","password","private-value"))

def test_nested_begin_diagnostic():
    err=OperationalError("BEGIN IMMEDIATE",{},sqlite3.OperationalError("cannot start a transaction within a transaction"))
    assert "Upgrade MSS-PyWeb" in migration_failure(err)

def test_busy_diagnostic():
    raw=sqlite3.OperationalError("database is locked")
    raw.sqlite_errorcode=sqlite3.SQLITE_BUSY
    assert "Close other writers" in migration_failure(OperationalError("BEGIN",{},raw))

def test_success_summary():
    assert migration_success([]).startswith("Nothing to migrate")
    assert migration_success(["0001_create.py"])=="Migrations applied: 1\n  Applied 0001_create.py"
