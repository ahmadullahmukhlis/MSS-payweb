import pytest
from pyweb.security import Signer

def test_identity_contract():
    signer=Signer(b"x"*32)
    opts={"issuer":"issuer","subject":"user","audience":"api"}
    token=signer.sign_identity_claims("access",{"role":"reader"},**opts)
    assert signer.verify_identity_claims("access",token,**opts)=={"role":"reader"}
    for key in opts:
        with pytest.raises(ValueError):
            signer.verify_identity_claims("access",token,**{**opts,key:"wrong"})
    with pytest.raises(ValueError): signer.sign_identity_claims("access",{"iss":"evil"},**opts)
    with pytest.raises(ValueError): signer.sign_identity_claims("access",{},**{**opts,"subject":" "})
