from unittest.mock import Mock
import pytest
from pyweb.pennant import Features

def test_group_feature_checks_use_one_snapshot_each():
    features=object.__new__(Features)
    features.snapshot=Mock(return_value={"a":True,"b":False})
    assert features.any_active("s",1,names=["a","b"]) is True
    assert features.all_active("s",1,names=["a","b"]) is False
    assert features.snapshot.call_count==2
    features.snapshot.return_value={}
    with pytest.raises(ValueError):features.all_active("s",1,names=[])
    with pytest.raises(ValueError):features.any_active("s",1,names=[])
