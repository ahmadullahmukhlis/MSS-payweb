from unittest.mock import MagicMock
import pytest
from pyweb.pennant import Features,Feature

@pytest.fixture
def features():
    db=MagicMock()
    db.transaction.return_value.__enter__.return_value.execute.return_value.all.return_value=[]
    return Features(db,{"on":Feature(10000),"off":Feature(0),"blocked":Feature(10000,lambda p:False)})

def test_names(features):assert features.names()==("on","off","blocked")

def test_rollout(features):assert features.rollout_basis_points("on")==10000

def test_decision_counts(features):assert features.count_by_decision("subject",None)=={"enabled":1,"disabled":2}

def test_reason_counts(features):assert features.count_by_reason("subject",None)=={"ineligible":1,"assignment":0,"rollout":2}

def test_require_active(features):
    features.require_active("on","subject",None)
    with pytest.raises(PermissionError):features.require_active("off","subject",None)
