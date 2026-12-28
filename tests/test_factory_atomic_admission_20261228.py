import pytest
from sqlalchemy import create_engine,select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
from pyweb.advanced import Factory

class Base(DeclarativeBase):pass
class Row(Base):
    __tablename__="factory_atomic_sequence_row"
    id:Mapped[int]=mapped_column(primary_key=True)

def test_derived_state_validates_original_defaults():
    f=Factory(dict,lambda:[("id",1)]).state({"name":"a"})
    with pytest.raises(TypeError):f.raw()
    async def state(row):return row
    with pytest.raises(TypeError):Factory(dict,lambda:{}).state(state).make()

def test_static_state_validation():
    with pytest.raises(TypeError):Factory(dict,lambda:{}).state({1:"a"})

def test_sequence_snapshot_before_callbacks():
    for method in ("raw_sequence","make_sequence"):
        states=[{"id":1},{"id":2}]
        def defaults():states[1]["id"]=99;return {}
        assert getattr(Factory(dict,defaults),method)(states)==[{"id":1},{"id":2}]

def test_for_each_snapshot():
    for method in ("raw_for_each","make_for_each"):
        values=[1,2]
        def callback(v):values.clear();return {"id":v}
        assert getattr(Factory(dict,lambda:{}),method)(values,callback)==[{"id":1},{"id":2}]

def test_atomic_sequence_rollback_and_outer_transaction():
    engine=create_engine("sqlite://");Base.metadata.create_all(engine)
    f=Factory(Row,lambda:{})
    with Session(engine) as s,s.begin():
        f.create(s,id=1)
        with pytest.raises(IntegrityError):f.create_sequence_atomic(s,[{"id":2},{"id":1}])
        assert s.scalars(select(Row.id)).all()==[1]
        f.create_sequence_atomic(s,[{"id":3}])
        assert s.scalars(select(Row.id).order_by(Row.id)).all()==[1,3]
    engine.dispose()
