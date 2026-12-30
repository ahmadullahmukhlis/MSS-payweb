import pytest
from pyweb.accounts import Accounts


def test_invalid_account_action_email_selectors_fail_before_transaction():
    class NoDatabase:
        def transaction(self):
            pytest.fail("unexpected transaction")
    class Owner:
        db=NoDatabase()
    owner=Owner()
    for email in ("", "x", "x"*255, "ß"*125+"@example.org", 123):
        with pytest.raises(ValueError,match="Invalid email"):
            Accounts.issue_reset_for_email(owner,email)
        with pytest.raises(ValueError,match="Invalid email"):
            Accounts.issue_verification_for_user(owner,1,expected_email=email)
