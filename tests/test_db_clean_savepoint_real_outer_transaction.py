from sqlalchemy import create_engine,select
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
from pyweb.database_session_cleanliness_contract import clean_savepoint,model_policy_savepoint

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="clean_savepoint_rollback"
    id:Mapped[int]=mapped_column(primary_key=True)

def test_outer_rollback():
    engine=create_engine("sqlite://")
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as session:
            with session.begin():
                with clean_savepoint(session):
                    session.add(Item(id=1))
                    session.flush()
                with model_policy_savepoint(session,{Item:{"new":1}}):
                    session.add(Item(id=2))
                session.rollback()
            assert session.scalars(select(Item)).all()==[]
    finally:engine.dispose()
