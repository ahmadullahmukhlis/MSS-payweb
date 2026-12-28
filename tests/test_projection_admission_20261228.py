import pytest
from sqlalchemy import create_engine,select
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
from types import SimpleNamespace as N
from pyweb import orm_query_projection_records as m

class Base(DeclarativeBase):pass
class Row(Base):
    __tablename__="projection_admission_rows"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]

def test_field_and_registry_validation():
    with pytest.raises(ValueError):m.projection_contract(Row,[[]])
    with pytest.raises(ValueError):m.projection_registry(Row,{"bad":{"other":[]}})
    with pytest.raises(PermissionError):m.projection_contract_select(Row,{"fields":["id"]},[[]])

def test_apply_snapshots_row():
    row={"id":1,"name":"a"}
    def transform(value):
        row["name"]="changed"
        return value
    assert m.projection_apply(row,m.projection_contract(Row,["id","name"],{"id":transform}))=={"id":1,"name":"a"}

def test_unique_budget_and_malformed_rows():
    for rows in ([{}],[{"id":[]}],[{"id":None}],[{"id":1},{"id":1}]):
        with pytest.raises(ValueError):m.projection_require_unique(rows,"id")
    with pytest.raises(ValueError):m.projection_require_unique([{"id":1},{"id":2}],"id",maximum=1)

def test_indexed_records_preserve_scope():
    engine=create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        s.add_all([Row(id=1,name="a"),Row(id=2,name="b")]);s.flush()
        q=N(model=Row,session=s,_select=lambda:select(Row).where(Row.id==2))
        assert m.projection_indexed_records(q,{"fields":["id","name"]},"id")=={2:{"id":2,"name":"b"}}
        with pytest.raises(ValueError):m.projection_indexed_records(q,{"fields":["name"]},"id")
    engine.dispose()
