from sqlalchemy import create_engine,select,literal
from sqlalchemy.orm import Session
from pyweb.orm_query_exists import query_count,query_exists

def test_bounded_query():
    with Session(create_engine("sqlite://")) as session:
        stmt=select(literal(1)).limit(0)
        assert query_count(session,stmt)==0
        assert not query_exists(session,stmt)
