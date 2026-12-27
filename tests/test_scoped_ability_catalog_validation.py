import pytest
from pyweb.sanctum import ScopedTokens,_ability_set,_stored_abilities

@pytest.mark.parametrize("values",[None,{"read":1},["read","read"]])
def test_invalid_catalog(values):
    with pytest.raises(ValueError): _ability_set(values)

def test_invalid_stored_catalog():
    assert not _stored_abilities('["read","read"]',frozenset({"read"}))

def test_identity_bounds():
    service=ScopedTokens(None,["read"])
    with pytest.raises(PermissionError): service.rotate(2**63,"a"*43,"a"*32,["read"])
    with pytest.raises(ValueError): service.listing(2**63)
