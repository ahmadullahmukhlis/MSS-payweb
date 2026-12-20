from sqlalchemy import select,literal,union_all,create_engine
from pyweb.orm_query_group_counts import group_counts

def test_minimum_group():
    source=union_all(select(literal("a").label("kind")),select(literal("a")),select(literal("b"))).subquery()
    with create_engine("sqlite://").connect() as conn:
        assert conn.execute(group_counts(select(source),["kind"],minimum_count=2)).all()==[("a",2)]
