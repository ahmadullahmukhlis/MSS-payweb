import pytest
from sqlalchemy import select,literal,union_all
from pyweb.database import Database
from pyweb.database_query_stream_budget import stream_rows
def test_stream():
    db=Database("sqlite://")
    stmt=union_all(select(literal(1)),select(literal(2)))
    with db.transaction() as s:
        assert [r[0] for r in stream_rows(s,stmt)]==[1,2]
        with pytest.raises(ValueError):list(stream_rows(s,stmt,max_rows=1))
