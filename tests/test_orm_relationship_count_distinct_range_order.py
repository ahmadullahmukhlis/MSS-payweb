from sqlalchemy import Table,Column,Integer,MetaData,create_engine,select
from pyweb.orm_relationship_count_query import composite_count_between,composite_count_order

def test_distinct_range():
    engine=create_engine("sqlite://")
    meta=MetaData()
    p=Table("parents",meta,Column("id",Integer,primary_key=True))
    c=Table("children",meta,Column("parent",Integer),Column("value",Integer))
    with engine.begin() as conn:
        meta.create_all(conn)
        conn.execute(p.insert(),[{"id":1},{"id":2}])
        conn.execute(c.insert(),[{"parent":1,"value":7},{"parent":1,"value":7},{"parent":2,"value":8},{"parent":2,"value":9}])
        stmt=composite_count_between(select(p.c.id),c,[c.c.parent],[p.c.id],1,1,distinct=c.c.value)
        assert conn.scalars(stmt).all()==[1]
        stmt=composite_count_order(select(p.c.id),c,[c.c.parent],[p.c.id],distinct=c.c.value)
        assert conn.scalars(stmt).all()==[2,1]
    engine.dispose()
