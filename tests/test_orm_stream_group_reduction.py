import pytest
from sqlalchemy import create_engine, select, literal, union_all
from sqlalchemy.orm import Session
from pyweb.orm_query_chunk_stream import stream_group_reduce

@pytest.fixture
def source():
    engine = create_engine("sqlite://")
    try:
        with Session(engine) as session:
            yield session, union_all(*(select(literal(v)) for v in [1,2,3,4]))
    finally:
        engine.dispose()

def test_group_reduce(source):
    session, statement = source
    assert stream_group_reduce(session, statement, lambda x:x%2, lambda a,x:a+x, lambda k:0, size=2) == {1:4,0:6}

@pytest.mark.parametrize("options", [{"maximum_groups":1}, {"maximum_rows":2}, {"maximum_groups":True}])
def test_budgets(source, options):
    session, statement = source
    with pytest.raises(ValueError):
        stream_group_reduce(session, statement, lambda x:x%2, lambda a,x:a+x, lambda k:0, **options)

def test_callback_failure(source):
    session, statement = source
    def fail(a,x):
        raise RuntimeError("failure")
    with pytest.raises(RuntimeError):
        stream_group_reduce(session, statement, lambda x:0, fail, lambda k:0)
    assert session.execute(select(literal(1))).scalar_one() == 1
