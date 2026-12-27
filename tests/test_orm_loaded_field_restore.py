import pytest
from sqlalchemy import String, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session
from pyweb.model_lifecycle import restore_loaded_changes

class Base(DeclarativeBase):
    pass

class Item(Base):
    __tablename__ = "restore_items"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    label: Mapped[str] = mapped_column(String(100))

def test_restore_selected():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        row = Item(name="old", label="original")
        session.add(row)
        session.flush()
        row.name = "new"
        row.label = "changed"
        assert restore_loaded_changes(row, ["name"]) == ("name",)
        assert row.name == "old"
        assert row.label == "changed"
        assert restore_loaded_changes(row, ["name"]) == ()
    engine.dispose()

def test_unavailable_original():
    row = Item(name="new", label="new")
    with pytest.raises(ValueError):
        restore_loaded_changes(row, ["name"])
