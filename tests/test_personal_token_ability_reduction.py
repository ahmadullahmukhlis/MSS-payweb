import pytest
from pyweb.personal_tokens import PersonalTokens

def test_reduction_validation():
    service=PersonalTokens(None,["read"],lambda *args:False)
    with pytest.raises(ValueError):service.reduce_abilities({"id":1},"bad",["read"])
    with pytest.raises(PermissionError):service.reduce_abilities({"id":1},"a"*32,["read"])
    with pytest.raises(PermissionError):service.reduce_abilities({"id":True},"a"*32,["read"])
