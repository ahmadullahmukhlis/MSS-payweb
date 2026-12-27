import pytest
from pyweb.security import Signer,PurposeRestrictedSigner
def test_restricted():
    s=PurposeRestrictedSigner(Signer(b"a"*32),["access"])
    token=s.sign_for("access",{"id":1})
    assert s.verify_for("access",token)=={"id":1}
    with pytest.raises(PermissionError):s.sign_for("reset",1)
    with pytest.raises(PermissionError):s.verify_for("reset",token)
    with pytest.raises(ValueError):PurposeRestrictedSigner(Signer(b"a"*32),["access","access"])
