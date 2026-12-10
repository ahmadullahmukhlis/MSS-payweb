from sqlalchemy import text
from pyweb.database import Database
from pyweb.monitoring_sql_statement_count_scope import StatementCounter
def test_counter():
    db=Database("sqlite://")
    counter=StatementCounter(db.engine)
    try:
        with counter.scope() as outer:
            with db.engine.connect() as conn:
                conn.execute(text("select 1"))
                with counter.scope() as inner:conn.execute(text("select 2"))
                conn.execute(text("select 3"))
        assert outer["statements"]==2 and inner["statements"]==1
    finally:counter.close()
