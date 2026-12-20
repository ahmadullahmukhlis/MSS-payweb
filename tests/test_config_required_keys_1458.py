import pytest
from pyweb.config_required_keys import required_keys
def test_required():
    assert required_keys({"a":False},["a"])=={"a":False}
    assert required_keys({"a":0},["a"])=={"a":0}
    assert required_keys({"a":""},["a"],reject_blank=False)=={"a":""}
    with pytest.raises(ValueError): required_keys({"a":" "},["a"])
    with pytest.raises(ValueError,match="Missing configuration keys: b"): required_keys({},["b","b"])
