import pytest
from sqlalchemy import create_engine,select,literal,union_all
from sqlalchemy.orm import Session
from pyweb.orm_query_chunk_stream import stream_partitions,each_partition

def test_chunks():
    q=union_all(*(select(literal(i)) for i in range(5)))
    with Session(create_engine("sqlite://")) as s:
        assert list(stream_partitions(s,q,size=2,scalars=True))==[(0,1),(2,3),(4,)]
        assert len(list(stream_partitions(s,q,size=3)))==2
        seen=[]
        assert each_partition(s,q,seen.append,size=2,scalars=True)==5
        assert seen==[(0,1),(2,3),(4,)]
        assert each_partition(s,q,lambda rows:False,size=2)==2
        with pytest.raises(ValueError): list(stream_partitions(s,q,size=0))
        with pytest.raises(TypeError): each_partition(s,q,None)
