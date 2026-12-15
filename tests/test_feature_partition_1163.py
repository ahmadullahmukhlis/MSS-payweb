from unittest.mock import Mock
from pyweb.pennant import Feature,Features
def test_partition_uses_one_snapshot():
    features=Features(None,{"a":Feature(),"b":Feature()})
    features.snapshot=Mock(return_value={"b":False,"a":True})
    assert features.partition("subject",None,names=["b","a"])=={"enabled":["a"],"disabled":["b"]}
    features.snapshot.assert_called_once_with("subject",None,names=["b","a"])
