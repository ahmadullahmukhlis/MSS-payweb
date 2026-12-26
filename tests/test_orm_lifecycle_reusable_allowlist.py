from itertools import repeat
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Model

class Item(Model):
    __tablename__="lifecycle_allowlist_generator"
    id:Mapped[int]=mapped_column(primary_key=True)
    code:Mapped[str]
    label:Mapped[str]

def test_allowlist_reused():
    engine=create_engine("sqlite://")
    Item.__table__.create(engine)
    try:
        with Session(engine) as s,s.begin():
            row=Item.first_or_create(s,{"code":"a"},{"label":"old"},allowed=iter(["code","label"]))
            assert row.label=="old"
            same=Item.update_or_create(s,{"code":"a"},{"label":"new"},allowed=iter(["code","label"]))
            assert same is row and row.label=="new"
            with pytest.raises(ValueError):row.fill({"label":"x"},allowed=repeat("label"))
    finally:engine.dispose()
