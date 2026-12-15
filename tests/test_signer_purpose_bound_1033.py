import pytest
from pyweb.security import Signer

def test_purpose_bound_signatures():
    s=Signer(b"x"*32)
    token=s.sign_for("email.verify",{"id":7})
    assert s.verify_for("email.verify",token)=={"id":7}
    with pytest.raises(ValueError):s.verify_for("password.reset",token)
    with pytest.raises(ValueError):s.verify_for("email.verify",s.sign(7))
    with pytest.raises(ValueError):s.sign_for("",7)
