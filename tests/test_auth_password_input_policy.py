import pytest
from pyweb.auth_password_input_policy import PasswordPolicy

def test_policy():
    policy=PasswordPolicy()
    assert policy.validate("a long passphrase with spaces")=="a long passphrase with spaces"
    with pytest.raises(ValueError):policy.validate("short")
    with pytest.raises(ValueError):policy.validate("a"*1025)
    with pytest.raises(ValueError):policy.validate("a compromised password",blocklist=lambda p:True)
