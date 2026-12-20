import pytest
from pyweb.auth_password_input_policy import PasswordPolicy
P='a valid long password'

def test_valid():
    assert PasswordPolicy().validate(P)==P

def test_whitespace_preserved():
    assert PasswordPolicy().validate(' '+P+' ')==' '+P+' '

def test_unicode():
    assert PasswordPolicy().validate('é'*15)=='é'*15

def test_byte_limit():
    with pytest.raises(ValueError): PasswordPolicy(max_bytes=512).validate('é'*257)

def test_character_limit():
    with pytest.raises(ValueError): PasswordPolicy(max_bytes=512).validate('x'*513)

def test_encoding():
    with pytest.raises(ValueError): PasswordPolicy().validate('x'*15+chr(0xd800))

def test_blocked():
    with pytest.raises(ValueError): PasswordPolicy().validate(P,blocklist=lambda _:True)

def test_allowed():
    assert PasswordPolicy().validate(P,blocklist=lambda _:False)==P

def test_malformed_blocklist():
    with pytest.raises(TypeError): PasswordPolicy().validate(P,blocklist=lambda _:None)

def test_async_blocklist():
    async def check(p): return False
    with pytest.raises(TypeError): PasswordPolicy().validate(P,blocklist=check)
