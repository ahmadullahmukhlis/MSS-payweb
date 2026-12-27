import pytest
from pyweb.horizon_history_retention import retention_exclude,retention_require_complete
def test_duplicate_exclusions():
    with pytest.raises(ValueError):retention_exclude({"cutoff":1,"items":[],"more":False},[1,1])
def test_negative_count():
    with pytest.raises(ValueError):retention_require_complete({"removed":-1,"more":False})
