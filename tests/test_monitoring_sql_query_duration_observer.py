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
    finally:observer.close()
