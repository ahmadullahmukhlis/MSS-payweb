from pyweb.pennant import Features
from pyweb.pennant_subject_reset import reset_subject
import pytest

def test_reset_rejects_non_string_before_lookup():
    features=object.__new__(Features)
    with pytest.raises(ValueError,match="Invalid feature name"):
        reset_subject(features,1,"user",[[1]],lambda *a:True)
