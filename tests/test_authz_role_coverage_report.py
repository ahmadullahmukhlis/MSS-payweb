from contextlib import contextmanager
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from pyweb.authorization import Authorization, Role, Permission, RoleGrant, UserRole
from pyweb.database import Model

def test_coverage_report():
    engine = create_engine("sqlite://")
    Model.metadata.create_all(engine, tables=[Role.__table__, Permission.__table__, RoleGrant.__table__, UserRole.__table__])
    class DB:
        @contextmanager
        def transaction(self):
            with Session(engine) as session, session.begin():
                yield session
    db = DB()
    try:
        with db.transaction() as session:
            session.add_all([Role(name="admin"), Role(name="empty"), Permission(name="read"), Permission(name="write")])
            session.flush()
            session.add_all([RoleGrant(role="admin", permission="read"), RoleGrant(role="admin", permission="write"),
                             UserRole(role="admin", user_id=1), UserRole(role="admin", user_id=2), UserRole(role="admin", user_id=3)])
        service = Authorization(db)
        assert service.role_coverage_report(["empty", "admin", "unknown"]) == {
            "admin": {"members": 3, "permissions": 2}, "empty": {"members": 0, "permissions": 0}}
    finally:
        engine.dispose()

@pytest.mark.parametrize("roles", [[], ["a","a"], ["INVALID"], "a"])
def test_invalid_roles(roles):
    with pytest.raises(ValueError):
        Authorization(None).role_coverage_report(roles)
