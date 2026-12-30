import pytest
from sqlalchemy import true
from pyweb.orm_tools import global_predicates


def test_global_scope_inventory_checked_before_any_callback():
    calls=[]
    def scope(model,session):
        calls.append((model,session))
        return true()
    class Invalid:
        __query_scopes__=(scope,None)
    with pytest.raises(TypeError,match="Expected callable query scopes"):
        global_predicates(Invalid,object())
    assert calls==[]
    class Valid:
        __query_scopes__=(scope,)
    session=object()
    assert len(global_predicates(Valid,session))==1
    assert calls==[(Valid,session)]
