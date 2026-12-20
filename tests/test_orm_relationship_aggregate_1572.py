import pytest
from sqlalchemy import MetaData,Table,Column,Integer,create_engine,select
from pyweb.orm_relationship_aggregate import relationship_aggregate
def test_aggregate():
    m=MetaData()
    p=Table("p",m,Column("id",Integer,primary_key=True))
    c=Table("c",m,Column("pid",Integer),Column("amount",Integer))
    e=create_engine("sqlite://")
    m.create_all(e)
    with e.begin() as db:
        db.execute(p.insert(),[{"id":1},{"id":2}])
        db.execute(c.insert(),[{"pid":1,"amount":2},{"pid":1,"amount":4}])
        def run(op,**kw):
            return db.execute(select(p.c.id,relationship_aggregate(c,c.c.pid,p.c.id,c.c.amount,op,**kw)).order_by(p.c.id)).all()
        assert run("sum")==[(1,6),(2,None)]
        assert run("avg")==[(1,3),(2,None)]
        assert run("min")==[(1,2),(2,None)]
        assert run("max",predicate=c.c.amount<4)==[(1,2),(2,None)]
        with pytest.raises(ValueError): run("bad")
