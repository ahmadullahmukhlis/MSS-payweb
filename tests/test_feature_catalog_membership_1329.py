from unittest.mock import Mock
from pyweb.pennant import Feature,Features
import pytest

def test_defined_never_evaluates_feature():
    db=Mock()
    eligibility=Mock(return_value=True)
    features=Features(db,{"checkout":Feature(10000,eligibility)})
    assert features.defined("checkout")
    assert not features.defined("missing")
    with pytest.raises(TypeError):features.defined(None)
    eligibility.assert_not_called()
    db.transaction.assert_not_called()
