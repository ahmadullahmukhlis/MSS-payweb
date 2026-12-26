import pytest
from sqlalchemy import create_engine,select,UniqueConstraint
from sqlalchemy.orm import Session,Mapped,mapped_column
from pyweb.database import Model
from pyweb.orm_native_upsert import upsert_rows

class Item(Model):
    __tablename__="native_upsert_auth_test"
    __table_args__=(UniqueConstraint("tenant","sku"),)
    id:Mapped[int]=mapped_column(primary_key=True)
    tenant:Mapped[str]
    sku:Mapped[str]
    label:Mapped[str]

def test_all_rows_preflight():
    engine=create_engine("sqlite://")
    Item.__table__.create(engine)
    rows=[{"tenant":"a","sku":"1","label":"first"},{"tenant":"b","sku":"1","label":"second"}]
    options={"conflict":["tenant","sku"],"allowed":["tenant","sku","label"],"update":["label"],"actor":"a"}
    try:
        with Session(engine) as session,session.begin():
            with pytest.raises(PermissionError):
                upsert_rows(session,Item,rows,authorize=lambda actor,row:row["tenant"]==actor,**options)
            assert session.scalars(select(Item)).all()==[]
            def allow(actor,row):
                row["label"]="mutated"
                return True
            assert upsert_rows(session,Item,rows,authorize=allow,**options).affected==2
            assert {x.label for x in session.scalars(select(Item))}=={"first","second"}
    finally:engine.dispose()
