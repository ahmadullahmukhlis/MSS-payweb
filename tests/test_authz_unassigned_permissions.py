from contextlib import contextmanager
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from pyweb.authorization import Authorization,Role,Permission,RoleGrant
from pyweb.database import Model

def test_unassigned_permissions():
    engine=create_engine("sqlite://")
    Model.metadata.create_all(engine,tables=[Role.__table__,Permission.__table__,RoleGrant.__table__])
    class DB:
        @contextmanager
        def transaction(self):
            with Session(engine) as s,s.begin():
                yield s
    db=DB()
    with db.transaction() as s:
        s.add_all([Role(name="reader"),Permission(name="read"),Permission(name="write"),Permission(name="publish")])
        s.flush()
        s.add(RoleGrant(role="reader",permission="read"))
    auth=Authorization(db)
    assert auth.unassigned_permissions(limit=1)=={"permissions":("publish",),"next_cursor":"publish"}
    assert auth.unassigned_permissions(after="publish")=={"permissions":("write",),"next_cursor":None}
    engine.dispose()

@pytest.mark.parametrize("limit",[0,True,501])
def test_invalid_limit(limit):
    with pytest.raises(ValueError):
        Authorization(None).unassigned_permissions(limit=limit)
