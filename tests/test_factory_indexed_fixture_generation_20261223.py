
import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.advanced import Factory
from pyweb.database import Model, Database
from pyweb.validation import Validator

class IndexedFactoryRow(Model):
    __tablename__="indexed_factory_row_20261223"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]

def test_generation():
    f=Factory(IndexedFactoryRow,lambda:{"name":"default"})
    assert f.raw_indexed(2,lambda i:{"name":str(i)})==[{"name":"0"},{"name":"1"}]
    assert [x.name for x in f.make_indexed(2,lambda i:{"name":str(i)})]==["0","1"]
    assert f.require_fields("name").raw()=={"name":"default"}
    assert f.validate_with(Validator({"name":"required|string"})).raw()=={"name":"default"}
    assert f.map_field("name",str.upper).raw()=={"name":"DEFAULT"}
    assert f.rename_field("name","label").raw()=={"label":"default"}
    assert f.raw_repeating(3,[{"name":"a"},{"name":"b"}])==[{"name":"a"},{"name":"b"},{"name":"a"}]
    assert [x.name for x in f.make_for_each(["a","b"],lambda v:{"name":v})]==["a","b"]
    with pytest.raises(ValueError):
        f.require_fields("missing").raw()

def test_persistence():
    db=Database("sqlite://")
    IndexedFactoryRow.__table__.create(db.engine)
    f=Factory(IndexedFactoryRow,lambda:{"name":"default"})
    try:
        with db.transaction() as session:
            f.create_indexed(session,2,lambda i:{"name":str(i)})
            f.create_for_each(session,["a","b"],lambda v:{"name":v})
            assert IndexedFactoryRow.query(session).count()==4
    finally:
        db.dispose()
