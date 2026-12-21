import pytest
from pyweb.auth_password_input_policy import *
CONFIG={"minimum_characters":15,"maximum_utf8_bytes":1024}
PASSWORD="a unique passphrase"
def test_config():assert password_policy_from_config(CONFIG)==PasswordPolicy()
def test_stricter():assert password_policy_stricter(PasswordPolicy(15,1024),PasswordPolicy(20,512))==PasswordPolicy(20,512)
def test_report():assert password_policy_report(PasswordPolicy())==CONFIG
def test_registry():assert password_policy_registry({"default":CONFIG})["default"]==PasswordPolicy()
def test_select():
    with pytest.raises(KeyError):password_policy_select({"default":CONFIG},"missing")
def test_blocklist():assert password_blocklist_union(lambda _:False,lambda _:True)(PASSWORD)
def test_named():assert password_policy_validate_named({"default":CONFIG},"default",PASSWORD)==PASSWORD
def test_confirm():
    with pytest.raises(ValueError):password_confirm_change(PasswordPolicy(),PASSWORD,PASSWORD,matches_current=lambda _:True)
def test_change():
    output=[]
    assert password_change_checked(PasswordPolicy(),PASSWORD,PASSWORD,verify_current=lambda:True,matches_current=lambda _:False,hash_password=lambda _:"encoded",persist=lambda x:output.append(x) or True)
    assert output==["encoded"]
def test_changes():assert password_policy_changes(PasswordPolicy(),PasswordPolicy(20))["minimum_characters"]["current"]==20
