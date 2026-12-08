import pytest
from sqlalchemy import text
from pyweb.database import Database
from pyweb.database_query_budget import query_budget

def test_budget():
    db=Database("sqlite://")
    with db.engine.connect() as c:
        with pytest.raises(RuntimeError):
            with query_budget(c,1) as stats:
                c.execute(text("select 1"))
                c.execute(text("select 2"))
        assert stats["count"]==2
        assert c.scalar(text("select 3"))==3
