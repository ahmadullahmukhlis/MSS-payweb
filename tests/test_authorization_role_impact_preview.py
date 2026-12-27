from contextlib import contextmanager

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from pyweb.authorization import Authorization, Role, Permission, RoleGrant, UserRole
from pyweb.database import Model


@pytest.fixture
def authz():
    engine = create_engine("sqlite://")
    Model.metadata.create_all(engine, tables=[
        Role.__table__, Permission.__table__, RoleGrant.__table__, UserRole.__table__
    ])

    class DB:
        @contextmanager
        def transaction(self):
            with Session(engine) as session, session.begin():
                yield session

    db = DB()
    with db.transaction() as session:
        session.add_all([Role(name="editor"), Role(name="reader"), Role(name="writer"), Role(name="empty")])
        session.add_all([Permission(name="read"), Permission(name="write"), Permission(name="publish")])
        session.flush()
        session.add_all([
            RoleGrant(role="editor", permission="read"),
            RoleGrant(role="editor", permission="publish"),
            RoleGrant(role="reader", permission="read"),
            RoleGrant(role="writer", permission="write"),
            UserRole(user_id=1, role="editor"),
            UserRole(user_id=1, role="reader"),
            UserRole(user_id=2, role="editor"),
            UserRole(user_id=2, role="writer"),
            UserRole(user_id=3, role="reader"),
        ])
    try:
        yield Authorization(db)
    finally:
        engine.dispose()


def test_effective_permission_impact_and_no_mutation(authz):
    assert authz.preview_role_permission_change("editor", ["write", "publish"]) == {
        "role": "editor", "member_count": 2, "added": {"write": 1},
        "removed": {"read": 1}, "unchanged": ("publish",),
    }
    assert authz.role_permissions("editor") == ("publish", "read")


def test_empty_role_and_removal(authz):
    assert authz.preview_role_permission_change("empty", ["read"]) == {
        "role": "empty", "member_count": 0, "added": {"read": 0},
        "removed": {}, "unchanged": (),
    }
    assert authz.preview_role_permission_change("editor", [])["removed"] == {
        "publish": 2, "read": 1,
    }


def test_no_changes(authz):
    assert authz.preview_role_permission_change("editor", ["read", "publish"]) == {
        "role": "editor", "member_count": 2, "added": {}, "removed": {},
        "unchanged": ("publish", "read"),
    }


@pytest.mark.parametrize("role,permissions", [
    ("unknown", []), ("editor", ["unknown"]), ("editor", ["read", "read"]),
    ("editor", "read"), ("INVALID", []), ("editor", ["read"] * 101),
])
def test_invalid_preview(authz, role, permissions):
    with pytest.raises(ValueError):
        authz.preview_role_permission_change(role, permissions)
