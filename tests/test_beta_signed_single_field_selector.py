import pytest
from pyweb.security import Signer


def test_single_field_verification_validates_selector_first():
    signer=Signer(b"x"*32)
    for key in (None,[],{},1,""):
        with pytest.raises(ValueError,match="Invalid signed field selector"):
            signer.verify_field("test","invalid",key,1)
    token=signer.sign_for("test",{"level":1})
    assert signer.verify_field("test",token,"level",1)=={"level":1}
    with pytest.raises(ValueError,match="Unexpected signed field"):
        signer.verify_field("test",token,"level",True)
