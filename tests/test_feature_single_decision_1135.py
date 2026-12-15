from unittest.mock import Mock
from pyweb.pennant import Features,Feature
def test_decision_delegates_to_scoped_policy():
    f=Features(None,{"launch":Feature(1000)})
    f.decisions=Mock(return_value={"launch":{"enabled":False,"reason":"ineligible"}})
    assert f.decision("launch","user",None)=={"enabled":False,"reason":"ineligible"}
    f.decisions.assert_called_once_with("user",None,names=("launch",))
