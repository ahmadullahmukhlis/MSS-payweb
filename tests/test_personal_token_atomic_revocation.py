import pytest
from pyweb.personal_tokens import PersonalTokens

def test_revoke_selection_validation():
    service=PersonalTokens(None,["read"],lambda *args:False)
    with pytest.raises(PermissionError): service.revoke_selected({"id":1},["a"*32])
    for ids in ([],["bad"],["a"*32]*2):
        with pytest.raises(ValueError): service.revoke_selected({"id":1},ids,confirmed=True)
    with pytest.raises(PermissionError): service.revoke_selected({"id":1},["a"*32],confirmed=True)
