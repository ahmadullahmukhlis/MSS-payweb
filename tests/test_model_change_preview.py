import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session
from pyweb.model_lifecycle import preview_loaded_changes

class Base(DeclarativeBase):
    pass

class Entry(Base):
    __tablename__="preview_entries"
    id:Mapped[int]=mapped_column(primary_key=True)
    label:Mapped[str]
    secret:Mapped[str]

def test_preview():
    engine=create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        row=Entry(label="old",secret="hidden")
        s.add(row)
        s.flush()
        row.label="new"
        assert preview_loaded_changes(row,["label"])=={"label":{"original_known":True,"original":"old","current_known":True,"current":"new"}}
        assert preview_loaded_changes(row,["id"])=={}
        with pytest.raises(ValueError):
            preview_loaded_changes(row,["secret"])
    engine.dispose()
