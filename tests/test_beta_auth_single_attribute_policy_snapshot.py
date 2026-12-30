import pytest
from fastapi import HTTPException
from pyweb.auth_guards import AuthManager,CallbackGuard,Principal


def test_attribute_policy_is_frozen_and_nested_types_are_strict():
    manager=AuthManager().register("api",CallbackGuard(lambda request:Principal(1,{"claims":{"level":1}})))
    expected={"level":True}
    dependency=manager.require_attribute("claims",expected)
    expected["level"]=1
    with pytest.raises(HTTPException) as error:
        dependency(object())
    assert error.value.status_code==403
    assert manager.require_attribute("claims",{"level":1})(object()).id==1
    with pytest.raises(HTTPException):
        manager.require_attribute("missing",None)(object())
