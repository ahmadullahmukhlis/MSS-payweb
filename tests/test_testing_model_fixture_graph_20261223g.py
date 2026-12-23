import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model,Database
from pyweb import testing_model_fixture_graph as m
class FixtureGraphParentG(Model):
    __tablename__="fixture_graph_parent_g"
    id:Mapped[int]=mapped_column(primary_key=True)
class FixtureGraphChildG(Model):
    __tablename__="fixture_graph_child_g"
    id:Mapped[int]=mapped_column(primary_key=True)
    parent_id:Mapped[int]
def test_fixture():
    nodes={"child":(FixtureGraphChildG,{"parent_id":m.fixture_ref("parent")}),"parent":(FixtureGraphParentG,{})}
    db=Database("sqlite://")
    FixtureGraphParentG.__table__.create(db.engine)
    FixtureGraphChildG.__table__.create(db.engine)
    assert m.fixture_order(nodes)==("parent","child")
    with db.transaction() as session:
        rows=m.build_fixtures(session,nodes)
        assert rows["child"].parent_id==rows["parent"].id
        assert m.fixture_projection(rows,{"child":["parent_id"]})["child"]["parent_id"]==rows["parent"].id
    db.engine.dispose()
def test_cycle():
    with pytest.raises(ValueError):m.fixture_order({"x":(FixtureGraphChildG,{"parent_id":m.fixture_ref("x")})})
