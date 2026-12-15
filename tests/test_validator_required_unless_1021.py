import pytest
from pyweb.validation import Validator,ValidationError

def test_required_unless_peer_matches():
    v=Validator({"mode":"string","detail":"required_unless:mode,none,auto|string"})
    assert v.validate({"mode":"auto"})=={"mode":"auto"}
    assert v.validate({"mode":"manual","detail":"ok"})=={"mode":"manual","detail":"ok"}
    with pytest.raises(ValidationError):v.validate({"mode":"manual"})
    with pytest.raises(ValidationError):v.validate({})
    with pytest.raises(ValueError):Validator({"x":"required_unless:mode"})
