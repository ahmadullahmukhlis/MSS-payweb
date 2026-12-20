import pytest
from pyweb import auth_password_input_policy as m
def policy():return m.PasswordPolicy(min_length=8)

def test_character_count():
    assert policy().character_count("é")==1

def test_byte_count():
    assert policy().byte_count("é")==2

def test_meets_minimum():
    assert not policy().meets_minimum("short")

def test_fits_byte_budget():
    assert not policy().fits_byte_budget("x"*1025)

def test_policy_description():
    assert policy().policy_description()["minimum_characters"]==8

def test_with_minimum():
    assert policy().with_minimum(12).min_length==12

def test_with_byte_budget():
    assert policy().with_byte_budget(512).max_bytes==512

def test_confirm():
    with pytest.raises(ValueError):
        policy().confirm("longpass","different")

def test_require_changed():
    with pytest.raises(ValueError):
        policy().require_changed("longpass",matches_current=lambda p:True)

def test_validate_with_checks():
    with pytest.raises(ValueError):
        policy().validate_with_checks("longpass",checks=[lambda p:False])
