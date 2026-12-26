from itertools import repeat
import pytest
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
from sqlalchemy import create_engine
from pyweb.orm_model_persistent_identity import identity_session_report,identity_state_counts

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="identity_state_item"
    id:Mapped[int]=mapped_column(primary_key=True)

def test_identity_states():
    engine=create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        item=Item(id=1)
        assert identity_state_counts([item],session)["transient"]==1
        session.add(item)
        assert identity_state_counts([item],session)["pending"]==1
        session.flush()
        assert identity_state_counts([item],session)["attached"]==1
        session.expunge(item)
        assert identity_state_counts([item],session)["detached"]==1
        with pytest.raises(ValueError):identity_session_report(repeat(item),session)
        with pytest.raises(ValueError):identity_state_counts(repeat(item),session,maximum=2)
