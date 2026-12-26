from sqlalchemy import create_engine,select,literal,union_all,event
from sqlalchemy.orm import Session
from pyweb.orm_query_exists import statement_exact_count

def test_exact_count_one_query():
    engine=create_engine("sqlite://")
    calls=[]
    @event.listens_for(engine,"before_cursor_execute")
    def observe(*args):calls.append(1)
    source=union_all(select(literal(1).label("n")),select(literal(2))).subquery()
    with Session(engine) as session:
        stmt=select(source)
        assert statement_exact_count(session,stmt,2)
        assert len(calls)==1
        assert not statement_exact_count(session,stmt,1)
        assert statement_exact_count(session,stmt.where(source.c.n==3),0)
        assert len(calls)==3
    engine.dispose()
