from sqlalchemy import create_engine,select
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Model
from pyweb import orm_mass_assignment_policy as assignment

class Item(Model):
    __tablename__="assignment_savepoint_rollback"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]

def test_assignment_rollback(monkeypatch):
    engine=create_engine("sqlite://")
    Item.__table__.create(engine)
    monkeypatch.setattr(assignment,"assignment_model_policy",lambda *args:None)
    monkeypatch.setattr(assignment,"assignment_validate_values",lambda row,contract:dict(row))
    try:
        with Session(engine) as s:
            with s.begin():
                result=assignment.assignment_create_batch(s,Item,[{"name":"a"}],{"policy":None},actor="owner",authorize=lambda *args:True)
                assert len(result)==1
                s.rollback()
            assert s.scalars(select(Item)).all()==[]
    finally:engine.dispose()
