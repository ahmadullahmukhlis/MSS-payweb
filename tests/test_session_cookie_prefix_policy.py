import pytest
from pyweb.security import Sessions

@pytest.mark.parametrize("name,secure",[("__Host-session",False),("__Secure-session",False),("__host-session",True),("__Http-",True),("Path",True)])
def test_invalid_cookie(name,secure):
    with pytest.raises(ValueError): Sessions(None,cookie=name,secure=secure)

@pytest.mark.parametrize("name",["__Host-session","__Secure-session","__Http-session","__Host-Http-session"])
def test_secure_cookie(name):
    assert Sessions(None,cookie=name).cookie==name
