from types import SimpleNamespace
import pytest
from sqlalchemy import create_engine,text
from pyweb.orm_tools import QueryMonitor,enforce_query_budget

def test_enforcement():
    engine=create_engine("sqlite://")
    try:
        with QueryMonitor(SimpleNamespace(engine=engine)) as monitor:
            with engine.connect() as conn:
                with enforce_query_budget(monitor,max_queries=1) as profile:
                    conn.execute(text("select 1"))
                assert profile.count==1
                with pytest.raises(RuntimeError,match="count"):
                    with enforce_query_budget(monitor,max_queries=0):
                        conn.execute(text("select 1"))
    finally:
        engine.dispose()
