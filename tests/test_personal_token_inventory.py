import pytest
from pyweb.personal_tokens import PersonalTokens

def test_inventory_denied():
    service=PersonalTokens(None,["read"],lambda *args:False)
    with pytest.raises(PermissionError): service.inventory({"id":1})

@pytest.mark.parametrize("limit",[True,0,1001])
def test_prune_limit(limit):
    service=PersonalTokens(None,["read"],lambda *args:True)
    with pytest.raises(ValueError): service.prune_batch(limit=limit)
