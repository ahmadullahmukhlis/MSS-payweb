import pytest
from pyweb.advanced import RolePolicy

@pytest.fixture
def policy():return RolePolicy({"reader":["read"],"editor":["read","edit"]})

def test_roles(policy):assert policy.roles()==("reader","editor")

def test_known_role(policy):
    assert policy.known_role("editor")
    assert not policy.known_role("unknown")

def test_roles_for(policy):assert policy.roles_for("edit")==("editor",)

def test_missing_abilities(policy):assert policy.missing_abilities(["reader"],["read","edit"])==frozenset({"edit"})

def test_authorize(policy):
    policy.authorize(["editor"],"edit")
    with pytest.raises(PermissionError):policy.authorize(["reader"],"edit")
