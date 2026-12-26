import pytest
from pyweb.database import Database,Model
from pyweb.pennant import Feature
from pyweb.pennant_scoped_features import ScopedFeatures,ScopedFeatureAssignment

@pytest.fixture
def features():
    db=Database("sqlite://")
    Model.metadata.create_all(db.engine,tables=[ScopedFeatureAssignment.__table__])
    yield ScopedFeatures(db,{"a":Feature(),"b":Feature()},namespace="one")
    db.dispose()

def row(feature="a",subject="u",expected=None,replacement=True):
    return dict(feature=feature,subject=subject,expected=expected,replacement=replacement)

def batch(f,*rows,authorize=lambda *args:True):
    return f.compare_many(rows,actor="admin",authorize=authorize)

def state(f,feature="a",subject="u"):
    return f.inspect(feature,subject,actor="admin",authorize=lambda *args:True)

def test_insert_batch(features):
    assert batch(features,row(),row("b"))
    assert state(features) is True and state(features,"b") is True

def test_conflict_rolls_back_insert(features):
    assert batch(features,row("b"))
    assert not batch(features,row(),row("b"))
    assert state(features) is None and state(features,"b") is True

def test_mixed_operations(features):
    assert batch(features,row(),row("b"))
    assert batch(features,row(expected=True,replacement=False),row("b",expected=True,replacement=None))
    assert state(features) is False and state(features,"b") is None

def test_conflict_rolls_back_update(features):
    assert batch(features,row(),row("b"))
    assert not batch(features,row(expected=True,replacement=False),row("b",expected=False,replacement=None))
    assert state(features) is True

def test_duplicate(features):
    with pytest.raises(ValueError):batch(features,row(),row(replacement=False))

def test_policy_preflight(features):
    with pytest.raises(PermissionError):batch(features,row(),row("b"),authorize=lambda actor,ns,op,f,*args:f=="a")
    assert state(features) is None

def test_namespace(features):
    assert batch(features,row())
    assert state(features.with_namespace("other")) is None

def test_subjects(features):
    assert batch(features,row(subject="u"),row(subject="v",replacement=False))
    assert state(features,subject="v") is False

def test_invalid_transition(features):
    with pytest.raises(ValueError):batch(features,row(replacement=None))

def test_unknown_feature(features):
    with pytest.raises(ValueError):batch(features,row(),row("unknown"))
    assert state(features) is None
