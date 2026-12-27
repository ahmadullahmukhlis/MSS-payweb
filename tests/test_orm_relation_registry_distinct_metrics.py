from sqlalchemy import create_engine,MetaData,Table,Column,Integer,select
from pyweb.orm_relationship_count_query import composite_counts_projection,composite_counts_filter
def test_registry_distinct_counts():
    engine=create_engine("sqlite://")
    meta=MetaData()
    p=Table("registry_parents",meta,Column("id",Integer,primary_key=True))
    c=Table("registry_children",meta,Column("parent",Integer),Column("value",Integer))
    try:
        with engine.begin() as conn:
            meta.create_all(conn)
            conn.execute(p.insert(),[{"id":1},{"id":2}])
            conn.execute(c.insert(),[{"parent":1,"value":3},{"parent":1,"value":3},{"parent":2,"value":4}])
            spec={"total":(c,[c.c.parent],[p.c.id],None),"unique_values":(c,[c.c.parent],[p.c.id],None,c.c.value)}
            assert conn.execute(composite_counts_projection(select(p.c.id),spec).order_by(p.c.id)).all()==[(1,2,1),(2,1,1)]
            assert conn.scalars(composite_counts_filter(select(p.c.id),spec,{"unique_values":("eq",1),"total":("gt",1)})).all()==[1]
    finally:engine.dispose()
