import pytest
from sqlalchemy import create_engine,MetaData,Table,Column,Integer
from pyweb.orm_relationship_latest_row import latest_related_rows

def test_latest():
    e=create_engine("sqlite://")
    m=MetaData()
    t=Table("children",m,Column("id",Integer,primary_key=True),Column("pid",Integer,nullable=False),Column("seq",Integer,nullable=False))
    m.create_all(e)
    with e.begin() as c:
        c.execute(t.insert(),[{"id":1,"pid":1,"seq":1},{"id":2,"pid":1,"seq":2},{"id":3,"pid":1,"seq":2},{"id":4,"pid":2,"seq":1}])
        q=latest_related_rows(t,"pid","seq","id")
        assert {r.id for r in c.execute(q)}=={3,4}
        assert len(c.execute(q).all())==2
        assert {r.id for r in c.execute(latest_related_rows(t,"pid","seq","id",predicate=t.c.id<3))}=={2}
        assert "_relation_rank" not in q.selected_columns.keys()
        with pytest.raises(ValueError): latest_related_rows(t,"missing","seq","id")
