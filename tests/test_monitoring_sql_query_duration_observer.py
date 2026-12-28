import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from pyweb.database import Database
from pyweb.monitoring_sql_query_duration_observer import QueryDuration
def test_duration():
    db=Database("sqlite://")
    records=[]
    observer=QueryDuration(db.engine,records.append,clock=lambda:1)
    try:
        with db.engine.connect() as conn:
            conn.execute(text("select 1"))
            with pytest.raises(DBAPIError):conn.execute(text("select * from missing_table"))
        assert records==[{"outcome":"completed","seconds":0},{"outcome":"failed","seconds":0}]
    finally:
        observer.close()
        db.dispose()

def test_duration_retains_untagged_begin_and_tagged_application_sql():
    db=Database("sqlite://")
    records=[]
    observer=QueryDuration(db.engine,records.append,clock=lambda:1)
    try:
        with db.engine.connect() as conn:
            conn.execute(text("select 1"))
            conn.exec_driver_sql("SELECT 2",execution_options={"_pyweb_internal_sqlite_begin":True})
            with pytest.raises(DBAPIError):
                conn.exec_driver_sql("BEGIN")
        assert records==[
            {"outcome":"completed","seconds":0},
            {"outcome":"completed","seconds":0},
            {"outcome":"failed","seconds":0},
        ]
        observer.close()
        with db.engine.connect() as conn:
            conn.execute(text("SELECT 3"))
        assert len(records)==3
    finally:
        observer.close()
        db.dispose()

@pytest.mark.parametrize("mode",["DEFERRED","IMMEDIATE","EXCLUSIVE"])
def test_duration_excludes_internal_transaction_modes(mode):
    db=Database("sqlite://")
    records=[]
    observer=QueryDuration(db.engine,records.append,clock=lambda:1)
    try:
        with db.engine.connect().execution_options(pyweb_sqlite_begin_mode=mode) as conn:
            conn.execute(text("SELECT 1"))
        assert records==[{"outcome":"completed","seconds":0}]
    finally:
        observer.close()
        db.dispose()

