import pytest
from sqlalchemy import create_engine,MetaData,Table,Column,Integer,select
from pyweb.orm_query_filter_operators import apply_filters
def test_filters():
    e=create_engine("sqlite://")
    m=MetaData()
    t=Table("items",m,Column("id",Integer,primary_key=True))
    m.create_all(e)
    with e.begin() as c:
        c.execute(t.insert(),[{"id":1},{"id":2},{"id":3}])
        run=lambda rows:c.execute(apply_filters(select(t),{"id":t.c.id},rows)).scalars().all()
        assert run([("id","eq",2)])==[2]
        assert run([("id","gt",1),("id","lt",3)])==[2]
        assert run([("id","in",[1,3])])==[1,3]
        with pytest.raises(ValueError): run([("id","bad",1)])
        with pytest.raises(ValueError): run([("secret","eq",1)])
