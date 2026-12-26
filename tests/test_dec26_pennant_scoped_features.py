import pytest
from pyweb.database import Database, Model
from pyweb.pennant import Feature
from pyweb.pennant_scoped_features import ScopedFeatures, ScopedFeatureAssignment
from pyweb.persistent_feature_assignments import FeatureAssignment, Assignments


@pytest.fixture
def features():
    db = Database("sqlite://")
    Model.metadata.create_all(db.engine, tables=[ScopedFeatureAssignment.__table__, FeatureAssignment.__table__])
    yield ScopedFeatures(db, {"new": Feature(), "on": Feature(10000),
                              "blocked": Feature(10000, lambda p: False)}, namespace="a")
    db.dispose()


def allow(*args):
    return True


def change(f, name="new", expected=None, replacement=True):
    return f.compare(name, "user", expected=expected, replacement=replacement, actor="admin", authorize=allow)


def test_namespace_isolation(features):
    assert change(features)
    assert features.active("new", "user", "user")
    assert not features.with_namespace("b").active("new", "user", "user")


def test_legacy_isolation(features):
    Assignments(features.db).set("new", "user", True)
    assert not features.active("new", "user", "user")


def test_eligibility_precedes_override(features):
    assert change(features, "blocked")
    assert not features.active("blocked", "user", "user")


def test_rollout(features):
    assert features.snapshot("user", "user") == {"new": False, "on": True, "blocked": False}


def test_conditional_insert(features):
    assert change(features)
    assert not change(features, replacement=False)


def test_compare_change(features):
    assert change(features)
    assert not change(features, expected=False, replacement=True)
    assert change(features, expected=True, replacement=False)
    assert features.inspect("new", "user", actor="admin", authorize=allow) is False


def test_conditional_remove(features):
    assert change(features)
    assert change(features, expected=True, replacement=None)
    assert features.inspect("new", "user", actor="admin", authorize=allow) is None


def test_inventory(features):
    assert change(features)
    assert features.inventory("user", actor="admin", authorize=allow) == {"new": True, "on": None, "blocked": None}


def test_namespace_reset(features):
    other = features.with_namespace("b")
    assert change(features)
    assert change(other)
    assert features.reset("user", names=["new"], actor="admin", authorize=allow) == 1
    assert other.active("new", "user", "user")


def test_policy_namespace(features):
    with pytest.raises(PermissionError):
        features.compare("new", "user", expected=None, replacement=True, actor="admin",
                         authorize=lambda actor, ns, *args: ns == "b")
