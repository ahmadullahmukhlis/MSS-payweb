import pytest
from pyweb.security import SigningKeyRing
def test_rotation():
    old=SigningKeyRing({"old":b"a"*32},"old")
    token=old.sign_for("access",{"id":1})
    current=SigningKeyRing({"old":b"a"*32,"new":b"b"*32},"new")
    assert current.verify_for("access",token)=={"id":1}
    assert current.sign_for("access",1).startswith("new.")
    with pytest.raises(ValueError):current.verify_for("other",token)
    with pytest.raises(ValueError):SigningKeyRing({"new":b"b"*32},"new").verify_for("access",token)
