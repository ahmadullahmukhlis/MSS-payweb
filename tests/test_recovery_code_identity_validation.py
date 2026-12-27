import pytest
from pyweb.recovery import RecoveryCodes

@pytest.mark.parametrize("uid",[True,0,-1,"1",2**63])
def test_identity(uid):
    with pytest.raises(ValueError): RecoveryCodes.replace(None,uid)
    with pytest.raises(ValueError): RecoveryCodes.count(None,uid)
    assert RecoveryCodes.consume(None,uid,"a"*32) is False

@pytest.mark.parametrize("count",[True,0,21,1.5])
def test_count(count):
    with pytest.raises(ValueError): RecoveryCodes.replace(None,1,count)
