from unittest.mock import Mock
from pyweb.pennant import Features

def test_inactive_names_uses_one_snapshot():
    f=object.__new__(Features)
    f.snapshot=Mock(return_value={"a":False,"b":True,"c":False})
    assert f.inactive_names("user",1,names=["a","b","c"])==["a","c"]
    f.snapshot.assert_called_once_with("user",1,names=["a","b","c"])
