import pytest
from pyweb.authorization import Authorization
@pytest.mark.parametrize("ids",[[],[True],[1,1],[0],[2**63]])
def test_invalid_selection(ids):
    with pytest.raises(ValueError):Authorization(None).shared_permissions(ids)
