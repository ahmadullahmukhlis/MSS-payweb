from contextlib import contextmanager

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from pyweb.authorization import Authorization, Role, Permission, RoleGrant, UserRole
from pyweb.database import Model


@pytest.fixture
def authz():
    engine = create_engine("sqlite://")
    # Isolate the role/permission query tables from unrelated application models.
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
        session.add_all([Role(name="reader"), Role(name="writer"), Role(name="editor")])
        session.add_all([Permission(name="read"), Permission(name="write")])
        session.flush()
        session.add_all([
            RoleGrant(role="reader", permission="read"),
            RoleGrant(role="editor", permission="read"),
            RoleGrant(role="editor", permission="write"),
            RoleGrant(role="writer", permission="write"),
            UserRole(user_id=1, role="reader"),
            UserRole(user_id=1, role="editor"),
            UserRole(user_id=2, role="reader"),
            UserRole(user_id=2, role="writer"),
            UserRole(user_id=3, role="writer"),
        ])
    try:
        yield Authorization(db)
    finally:
        engine.dispose()


def test_any_permissions_deduplicated_and_paginated(authz):
    first = authz.permission_impact(["read", "write"], limit=2)
    assert first == {"user_ids": (1, 2), "next_cursor": 2}
    assert authz.permission_impact(["read", "write"], after=first["next_cursor"], limit=2) == {
        "user_ids": (3,), "next_cursor": None
    }


def test_all_permissions_across_roles(authz):
    assert authz.permission_impact(["read", "write"], require_all=True) == {
        "user_ids": (1, 2), "next_cursor": None
    }


def test_unknown_permission_and_exhausted_cursor(authz):
    assert authz.permission_impact(["unknown"]) == {"user_ids": (), "next_cursor": None}
    assert authz.permission_impact(["read"], after=3) == {"user_ids": (), "next_cursor": None}
    assert authz.permission_impact(["read", "unknown"], require_all=True)["user_ids"] == ()


@pytest.mark.parametrize("permissions,kwargs", [
    ([], {}), ("read", {}), (["read", "read"], {}),
    (["INVALID"], {}), (["read"], {"limit": 0}),
    (["read"], {"limit": 501}), (["read"], {"after": -1}),
    (["read"], {"after": True}), (["read"], {"require_all": 1}),
])
def test_invalid_selection(authz, permissions, kwargs):
    with pytest.raises(ValueError):
        authz.permission_impact(permissions, **kwargs)
