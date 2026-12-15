from unittest.mock import Mock
from pyweb.pennant import Features

def test_active_names_uses_scoped_snapshot():
    f=object.__new__(Features)
    f.snapshot=Mock(return_value={"a":True,"b":False,"c":True})
    assert f.active_names("user",7,names=["a","b","c"])==["a","c"]
    f.snapshot.assert_called_once_with("user",7,names=["a","b","c"])
