import pytest
from sqlalchemy import create_engine,Integer,String,inspect
from sqlalchemy.orm import Session,Mapped,mapped_column
from sqlalchemy.exc import InvalidRequestError
from pyweb.database import Model

class StrictProjection(Model):
    __tablename__="orm_strict_sync_projection"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    label:Mapped[str]=mapped_column(String)
    detail:Mapped[str]=mapped_column(String)
    secret:Mapped[str]=mapped_column(String)

def test_strict_projection():
    engine=create_engine("sqlite://")
    try:
        StrictProjection.__table__.create(engine)
        with Session(engine) as s:
            s.add(StrictProjection(label="ok",detail="deferred",secret="hidden"))
            s.flush()
            s.expunge_all()
            q=StrictProjection.query(s)
            row=q.select_only("label").without_lazy_relationships().first()
            assert row.label=="ok"
            assert {"detail","secret"}<=inspect(row).unloaded
            with pytest.raises(InvalidRequestError):_ = row.detail
            for names in ((),("secret",),("unknown",),("label","label")):
                with pytest.raises(ValueError):q.select_only(*names)
    finally:engine.dispose()
