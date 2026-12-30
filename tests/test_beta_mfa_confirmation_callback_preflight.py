from types import SimpleNamespace
import pytest
from pyweb.accounts import Accounts


def test_invalid_enrollment_confirmation_fails_before_database_or_totp():
    def unexpected(*args):
        pytest.fail("Unexpected TOTP or database operation")
    owner=SimpleNamespace(encryption=object(),matching_step=unexpected,db=SimpleNamespace(transaction=unexpected))
    async def async_confirm(*args):return True
    async def async_generator(*args):yield True
    def generator(*args):yield True
    for callback in (False,object(),async_confirm,async_generator,generator):
        with pytest.raises(TypeError,match="Expected synchronous enrollment confirmation"):
            Accounts.enable_mfa(owner,1,"secret","123456",confirm_pending=callback)
