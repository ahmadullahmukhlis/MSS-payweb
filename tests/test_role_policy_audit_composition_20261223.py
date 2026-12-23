import pytest
from pyweb.advanced import RolePolicy

@pytest.fixture
def policy():
    return RolePolicy({"reader": ["read"], "editor": ["read", "edit"], "admin": ["read", "edit", "delete"]})


def test_known_roles(policy):
    assert policy.known_roles(["reader", "x"]) == ("reader",)

def test_unknown_roles(policy):
    assert policy.unknown_roles(["reader", "x"]) == ("x",)

def test_require_known_roles(policy):
    assert policy.require_known_roles(["reader"]) == ("reader",)

def test_all_abilities(policy):
    assert policy.all_abilities() == frozenset({"read", "edit", "delete"})

def test_common_abilities(policy):
    assert policy.common_abilities(["reader", "admin"]) == frozenset({"read"})

def test_exclusive_abilities(policy):
    assert policy.exclusive_abilities("admin") == frozenset({"delete"})

def test_ability_sources(policy):
    assert policy.ability_sources(["reader", "editor"], "edit") == ("editor",)

def test_with_role(policy):
    assert policy.with_role("guest", ["browse"]).allows(["guest"], "browse") and not policy.known_role("guest")

def test_without_roles(policy):
    assert not policy.without_roles(["admin"]).known_role("admin") and policy.known_role("admin")

def test_compare_role_sets(policy):
    assert policy.compare_role_sets(["reader"], ["editor"]) == {"granted": frozenset({"edit"}), "revoked": frozenset(), "retained": frozenset({"read"})}

def test_unknown_roles_fail_closed(policy):
    with pytest.raises(PermissionError):
        policy.common_abilities(["admin", "unknown"])
