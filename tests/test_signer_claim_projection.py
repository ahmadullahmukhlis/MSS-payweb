import pytest
from pyweb.security import Signer
def test_projection():
    s=Signer(b"a"*32)
    t=s.sign_for("access",{"id":1,"private":"secret"})
    assert s.project_verified_fields("access",t,["id"])=={"id":1}
    with pytest.raises(ValueError):s.project_verified_fields("access",t,["missing"])
    with pytest.raises(ValueError):s.project_verified_fields("access",t,["id","id"])
