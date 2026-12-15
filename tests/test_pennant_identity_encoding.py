import pytest
from pyweb.persistent_feature_assignments import Assignments

@pytest.mark.parametrize("feature,subject",[("a\x00","b"),("a","b\x00"),("a","\ud800")])
def test_invalid_assignment_identity(feature,subject):
    with pytest.raises(ValueError,match="Invalid assignment identity"):
        Assignments.validate(feature,subject)

def test_multilingual_identity():
    Assignments.validate("feature","کارن")
