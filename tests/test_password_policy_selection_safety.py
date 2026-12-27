import pytest
from pyweb.auth_password_input_policy import PasswordPolicy,password_policy_registry,password_policy_select,password_policy_effective,password_policy_public_document

def test_registry_validation():
    config={"minimum_characters":15,"maximum_utf8_bytes":1024}
    for name in [" ","x"*129]:
        with pytest.raises(ValueError): password_policy_registry({name:config})
    registry={"default":config}
    with pytest.raises(ValueError): password_policy_select(registry,[])
    with pytest.raises(ValueError): password_policy_effective(registry,["default","default"])
    with pytest.raises(TypeError): password_policy_public_document(None)

def test_awaitable_blocklist():
    class Awaitable:
        def __await__(self): yield
    with pytest.raises(TypeError): PasswordPolicy().validate("a sufficiently long password",blocklist=lambda p:Awaitable())
