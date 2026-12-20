import pytest
from pyweb.auth_password_input_policy import PasswordPolicy

def test_password_callbacks():
    policy=PasswordPolicy()
    password="a sufficiently long password"
    async def check(value):return True
    with pytest.raises(TypeError):policy.validate_with_checks(password,checks=[check])
    with pytest.raises(TypeError):policy.require_changed(password,matches_current=check)
    assert policy.require_changed(password,matches_current=lambda v:False)==password
