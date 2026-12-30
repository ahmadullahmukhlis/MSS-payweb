import pytest
from pyweb.security import Signer


def test_claim_verification_matches_signing_key_contract():
    signer=Signer(b"x"*32)
    token=signer.sign_for("auth",{"audience":"app","claims":{"":1}})
    with pytest.raises(ValueError,match="Invalid signed claims"):
        signer.verify_claims("auth",token,audience="app")
    valid=signer.sign_claims("auth",{"role":"user"},audience="app")
    assert signer.verify_claims("auth",valid,audience="app")=={"role":"user"}


def test_signed_allowlist_rejects_blank_and_oversized_fields():
    signer=Signer(b"x"*32)
    for fields in ([""],["role",""],[str(i) for i in range(101)]):
        with pytest.raises(ValueError,match="Invalid fields"):
            signer.verify_allowed_fields("auth","invalid",fields)
    token=signer.sign_for("auth",{"role":"user"})
    assert signer.verify_allowed_fields("auth",token,["role"])=={"role":"user"}
