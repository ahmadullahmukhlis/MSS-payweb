import pytest
from pyweb.social_mfa_challenge import issue,complete

def test_invalid_challenge():
    class Session:
        def get(self,*args):return None
    with pytest.raises(ValueError):issue(Session(),1,"short")
    with pytest.raises(PermissionError):complete(Session(),None,"invalid","browser","123456")
