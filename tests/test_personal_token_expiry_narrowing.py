import pytest
from pyweb.personal_tokens import PersonalTokens
def test_shorten():
    s=PersonalTokens(None,["read"],lambda *a:False)
    with pytest.raises(ValueError):s.shorten_lifetime({"id":1},"a"*32,ttl=True)
    with pytest.raises(PermissionError):s.shorten_lifetime({"id":1},"a"*32,ttl=10)
    with pytest.raises(ValueError):s.shorten_lifetime({"id":1},"bad",ttl=10)
