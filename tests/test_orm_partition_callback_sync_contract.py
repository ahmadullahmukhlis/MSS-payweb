import pytest
from sqlalchemy import select,literal,create_engine
from sqlalchemy.orm import Session
from pyweb.orm_query_chunk_stream import each_partition

def test_partition_sync_callbacks():
    engine=create_engine("sqlite://")
    with Session(engine) as session:
        async def callback(rows):return True
        with pytest.raises(TypeError):each_partition(session,select(literal(1)),callback,scalars=True)
        seen=[]
        assert each_partition(session,select(literal(1)),lambda rows:seen.append(rows),scalars=True)==1
        assert seen==[(1,)]
    engine.dispose()
