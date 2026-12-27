import pytest
from pyweb.accounts import Accounts
def test_prune_validation():
    a=Accounts(None)
    for args in ({"limit":True},{"limit":501},{"purpose":"bad"}):
        with pytest.raises(ValueError):a.prune_account_action_batch(1,**args)
    with pytest.raises(ValueError):a.prune_account_action_batch(True)
