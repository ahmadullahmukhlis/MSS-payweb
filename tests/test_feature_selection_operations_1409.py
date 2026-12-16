import pytest
from unittest.mock import MagicMock
from pyweb.pennant import Features,Feature

@pytest.fixture
def features():
    db=MagicMock()
    db.transaction.return_value.__enter__.return_value.execute.return_value.all.return_value=[]
    return Features(db,{"on":Feature(10000),"off":Feature(0)})

def test_defined_all(features):
    assert features.defined_all(["on","off"])
    assert not features.defined_all(["on","unknown"])

def test_undefined(features):assert features.undefined_names(["on","unknown"])==["unknown"]

def test_none_active(features):
    assert features.none_active("subject",None,names=["off"])
    assert not features.none_active("subject",None,names=["on"])

def test_require_all(features):
    features.require_all_active("subject",None,names=["on"])
    with pytest.raises(PermissionError):features.require_all_active("subject",None,names=["on","off"])

def test_require_any(features):
    features.require_any_active("subject",None,names=["on","off"])
    with pytest.raises(PermissionError):features.require_any_active("subject",None,names=["off"])
