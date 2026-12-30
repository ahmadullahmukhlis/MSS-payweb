import pytest
from pyweb.auth_guards import AuthManager,CallbackGuard


def test_guard_configuration_is_validated_before_duplicate_check():
    for default in (None,[],"","INVALID","a"*65):
        with pytest.raises(ValueError,match="Invalid default guard"):AuthManager(default=default)
    manager=AuthManager()
    guard=CallbackGuard(lambda request:None)
    manager.register("api",guard)
    with pytest.raises(TypeError,match="Invalid guard"):
        manager.register_if_missing("api",None)
    assert manager.register_if_missing("api",guard) is False
    assert manager.guard() is guard
    assert manager.register_if_missing("web",guard)
