from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
from pyweb.model_lifecycle import loaded_state_report

class Base(DeclarativeBase):
    pass

class Item(Base):
    __tablename__="loaded_state_items"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
    label:Mapped[str]

def test_loaded_states():
    engine=create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        row=Item(name="old",label="x")
        s.add(row)
        s.flush()
        row.name="new"
        s.expire(row,["label"])
        report=loaded_state_report(row,["name","label"])
        assert report["name"]=={"loaded":True,"expired":False,"dirty":True}
        assert report["label"]=={"loaded":False,"expired":True,"dirty":False}
    engine.dispose()
