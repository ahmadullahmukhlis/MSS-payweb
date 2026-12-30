import pytest
from fastapi import HTTPException
from pyweb.auth_guards import AuthManager,CallbackGuard,Principal,principal_field_policy


@pytest.mark.parametrize("fields",[["email",[]],["email",{}],["id"],[""],["email","email"]])
def test_invalid_principal_field_policy(fields):
    with pytest.raises(ValueError,match="Invalid principal fields"):
        principal_field_policy(fields)


def test_guest_guard_selection_is_validated_when_dependency_is_created():
    manager=AuthManager().register("api",CallbackGuard(lambda request:None))
    with pytest.raises(ValueError,match="Invalid guard selection"):
        manager.guest("missing")
    dependency=manager.guest()
    manager.register("other",CallbackGuard(lambda request:Principal(1,{}))).set_default("other")
    assert dependency(object()) is None
    with pytest.raises(HTTPException) as exc:
        manager.guest()(object())
    assert exc.value.status_code==403
