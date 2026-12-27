import pytest
from pyweb.personal_tokens import PersonalTokens
def test_expiring_validation():
    t=PersonalTokens(None,["read"],lambda *a:False)
    with pytest.raises(ValueError):t.expiring({"id":1},within=True)
    with pytest.raises(ValueError):t.expiring({"id":1},limit=101)
    with pytest.raises(PermissionError):t.expiring({"id":1})
