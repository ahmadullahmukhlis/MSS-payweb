import pytest
from sqlalchemy import create_engine,select,literal
from sqlalchemy.orm import Session
from pyweb.database_query_stream_budget import stream_rows,stream_map,stream_filter,stream_reduce,stream_each

def test_sync_callbacks():
    async def callback(*args):return True
    engine=create_engine("sqlite://")
    with Session(engine) as s:
        stmt=select(literal(1))
        for run in (lambda:list(stream_rows(s,stmt,cancelled=callback)),lambda:list(stream_map(s,stmt,callback)),lambda:list(stream_filter(s,stmt,callback)),lambda:stream_reduce(s,stmt,callback,0),lambda:stream_each(s,stmt,callback)):
            with pytest.raises(TypeError):run()
        with pytest.raises(TypeError):list(stream_filter(s,stmt,lambda r:1))
        assert list(stream_map(s,stmt,lambda r:r[0]))==[1]
    engine.dispose()
