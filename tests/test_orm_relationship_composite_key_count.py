from sqlalchemy import Table,Column,Integer,MetaData,create_engine,select
from pyweb.orm_relationship_aggregate import relationship_composite_aggregate

def test_composite_relationship_aggregate():
    engine=create_engine("sqlite://")
    meta=MetaData()
    parent=Table("composite_parent",meta,Column("tenant",Integer),Column("id",Integer))
    child=Table("composite_child",meta,Column("tenant",Integer),Column("owner",Integer),Column("amount",Integer))
    with engine.begin() as conn:
        meta.create_all(conn)
        conn.execute(parent.insert(),[{"tenant":1,"id":1},{"tenant":2,"id":1}])
        conn.execute(child.insert(),[{"tenant":1,"owner":1,"amount":5},{"tenant":1,"owner":1,"amount":5},{"tenant":2,"owner":1,"amount":9}])
        keys=[(child.c.tenant,parent.c.tenant),(child.c.owner,parent.c.id)]
        count=relationship_composite_aggregate(child,keys,"count")
        distinct=relationship_composite_aggregate(child,keys,"count_distinct",value=child.c.amount)
        assert conn.execute(select(parent.c.tenant,count,distinct).order_by(parent.c.tenant)).all()==[(1,2,1),(2,1,1)]
    engine.dispose()
