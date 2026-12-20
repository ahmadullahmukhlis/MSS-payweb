import pytest
from pyweb.auth_password_input_policy import PasswordPolicy
from pyweb.auth_password_confirmation_pair import confirm_password
P='a-long-password-123'

def test_matching():
    assert confirm_password(P,P)==P

def test_mismatch():
    with pytest.raises(ValueError): confirm_password(P,P+'x')

def test_minimum_length():
    with pytest.raises(ValueError): confirm_password('short','short')

def test_custom_policy():
    assert confirm_password('12345678','12345678',policy=PasswordPolicy(min_length=8))=='12345678'

def test_blocklisted():
    with pytest.raises(ValueError): confirm_password(P,P,blocklist=lambda _:True)

def test_blocklist_pass():
    assert confirm_password(P,P,blocklist=lambda _:False)==P

def test_unicode_preserved():
    p='é'*15
    assert confirm_password(p,p)==p

def test_no_normalization():
    with pytest.raises(ValueError): confirm_password('é'*15,'e\u0301'*15)

def test_byte_limit():
    with pytest.raises(ValueError): confirm_password('é'*300,'é'*300,policy=PasswordPolicy(max_bytes=512))

def test_wrong_type():
    with pytest.raises(ValueError): confirm_password(P,None)
