from sqlalchemy import text
from pyweb.database import Database
from pyweb.monitoring_sql_pool_wait_timing import observed_connection
def test_connection():
    db=Database("sqlite://")
    records=[]
    with observed_connection(db,records.append,clock=lambda:1) as conn:
        assert conn.execute(text("select 1")).scalar()==1
    assert conn.closed
    assert records==[{"outcome":"acquired","seconds":0}]
