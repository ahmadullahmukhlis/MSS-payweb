from contextlib import contextmanager
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from pyweb.authorization import Authorization,Role,RoleGrant,Permission
from pyweb.database import Model

def test_permissionless_roles():
    engine=create_engine("sqlite://")
    Model.metadata.create_all(engine,tables=[Role.__table__,Permission.__table__,RoleGrant.__table__])
    class DB:
        @contextmanager
        def transaction(self):
            with Session(engine) as s,s.begin():
                yield s
    db=DB()
    try:
        with db.transaction() as s:
            s.add_all([Role(name="alpha"),Role(name="beta"),Role(name="gamma"),Permission(name="read")])
            s.flush()
            s.add(RoleGrant(role="beta",permission="read"))
        auth=Authorization(db)
        assert auth.permissionless_roles(limit=1)=={"roles":("alpha",),"next_cursor":"alpha"}
        assert auth.permissionless_roles(after="alpha")=={"roles":("gamma",),"next_cursor":None}
    finally:
        engine.dispose()

@pytest.mark.parametrize("limit",[0,True,501])
def test_invalid_limit(limit):
    with pytest.raises(ValueError):
        Authorization(None).permissionless_roles(limit=limit)
