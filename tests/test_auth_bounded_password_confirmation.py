import pytest
from pyweb.auth_password_input_policy import PasswordPolicy

def test_confirmation_budget_and_preflight():
    policy=PasswordPolicy(min_length=8,max_bytes=512)
    calls=[]
    def blocklist(password):
        calls.append(password)
        return False
    for invalid in ("x"*513,"é"*300,"wrongpass",None):
        with pytest.raises(ValueError):policy.confirm("goodpass",invalid,blocklist=blocklist)
    assert not calls
    assert policy.confirm("goodpass","goodpass",blocklist=blocklist)=="goodpass"
    assert calls==["goodpass"]
