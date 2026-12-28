import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
from pyweb.model_lifecycle import require_clean_fields

class Base(DeclarativeBase):
    pass

class Item(Base):
    __tablename__="clean_field_items"
    id:Mapped[int]=mapped_column(primary_key=True)
    label:Mapped[str]

def test_clean_fields():
    engine=create_engine("sqlite://")
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as s:
            item=Item(label="old")
            s.add(item)
            s.flush()
            assert require_clean_fields(item,["label"]) is item
            item.label="new"
            with pytest.raises(ValueError):
                require_clean_fields(item,["label"])
            s.flush()
            s.expire(item,["label"])
            with pytest.raises(ValueError):
                require_clean_fields(item,["label"])
    finally:
        engine.dispose()
