import pytest
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from pyweb.database import Database
from pyweb.database_session_cleanliness_contract import clean_session
class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="item"
    id:Mapped[int]=mapped_column(primary_key=True)
def test_clean():
    db=Database("sqlite://")
    Base.metadata.create_all(db.engine)
    with pytest.raises(RuntimeError):
        with clean_session(db) as s:s.add(Item(id=1))
    with clean_session(db) as s:
        assert s.get(Item,1) is None
        s.add(Item(id=2))
        s.flush()
    with db.transaction() as s:assert s.get(Item,2) is not None
