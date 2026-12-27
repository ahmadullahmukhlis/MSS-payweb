import pytest
from pyweb.accounts import Accounts
@pytest.mark.parametrize("uid,purpose,raw",[(True,"reset-password","a"*43),(1,"bad","a"*43),(1,"reset-password","bad")])
def test_invalid_action(uid,purpose,raw):
    with pytest.raises(ValueError):Accounts(None).action_token_status(uid,purpose,raw)
