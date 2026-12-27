from contextlib import contextmanager
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from pyweb.authorization import Authorization, Role, Permission, RoleGrant, UserRole
from pyweb.database import Model

def test_permission_matrix():
    engine = create_engine("sqlite://")
    Model.metadata.create_all(engine, tables=[Role.__table__, Permission.__table__, RoleGrant.__table__, UserRole.__table__])
    class DB:
        @contextmanager
        def transaction(self):
            with Session(engine) as session, session.begin():
                yield session
    db = DB()
    try:
        with db.transaction() as s:
            s.add_all([Role(name="reader"), Permission(name="read")])
            s.flush()
            s.add_all([RoleGrant(role="reader", permission="read"), UserRole(user_id=1, role="reader")])
        assert Authorization(db).permission_matrix([1,2], ["read","write"]) == {
            1:{"read":True,"write":False},2:{"read":False,"write":False}}
    finally:
        engine.dispose()

@pytest.mark.parametrize("ids,permissions", [([],["read"]),([True],["read"]),([1,1],["read"]),([1],["read","read"])])
def test_invalid_matrix(ids, permissions):
    with pytest.raises(ValueError):
        Authorization(None).permission_matrix(ids, permissions)
