import pytest
from pyweb.security import Sessions

@pytest.mark.parametrize("kwargs",[{"ttl":0},{"ttl":True},{"ttl":365*86400+1},{"secure":"yes"},{"cookie":"bad name"},{"cookie":"a;b"},{"cookie":""}])
def test_invalid_session_settings(kwargs):
    with pytest.raises(ValueError):Sessions(None,**kwargs)

def test_valid_session_settings():
    sessions=Sessions(None,ttl=60,cookie="custom_session",secure=False)
    assert sessions.ttl==60 and sessions.cookie=="custom_session"
