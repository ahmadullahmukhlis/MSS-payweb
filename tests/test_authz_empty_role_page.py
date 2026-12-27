from contextlib import contextmanager
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from pyweb.authorization import Authorization,Role,UserRole
from pyweb.database import Model

def test_empty_roles():
    engine=create_engine("sqlite://")
    Model.metadata.create_all(engine,tables=[Role.__table__,UserRole.__table__])
    class DB:
        @contextmanager
        def transaction(self):
            with Session(engine) as s,s.begin():
                yield s
    db=DB()
    with db.transaction() as s:
        s.add_all([Role(name="a"),Role(name="b"),Role(name="c")])
        s.flush()
        s.add(UserRole(user_id=1,role="b"))
    auth=Authorization(db)
    assert auth.empty_roles(limit=1)=={"roles":("a",),"next_cursor":"a"}
    assert auth.empty_roles(after="a")=={"roles":("c",),"next_cursor":None}
    engine.dispose()

@pytest.mark.parametrize("limit",[0,True,501])
def test_invalid_limit(limit):
    with pytest.raises(ValueError):
        Authorization(None).empty_roles(limit=limit)
