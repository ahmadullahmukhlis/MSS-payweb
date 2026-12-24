import pytest
from sqlalchemy import select,literal
from pyweb.orm_query_conditional_scopes import scope_authorized,apply_scopes

def test_policy_cannot_mutate_scope_arguments_or_registry():
    registry={"filter":lambda stmt,value:stmt.where(literal(value["n"])==literal(1))}
    requested={"filter":{"n":1}}
    def authorize(actor,key,value):
        value["n"]=2
        requested.clear()
        registry.clear()
        return True
    result=scope_authorized(select(literal(1)),registry,requested,actor=1,authorize=authorize)
    assert list(result.compile().params.values())==[1,1,1]

def test_unknown_or_excessive_scope_does_not_call_policy():
    def deny(*args):pytest.fail("policy called")
    with pytest.raises(ValueError):
        scope_authorized(select(literal(1)),{},{"unknown":1},actor=1,authorize=deny)

def test_invalid_statement_rejected_even_without_scopes():
    with pytest.raises(TypeError):apply_scopes(None,{},{})

def test_denial_before_scope_callback():
    def scope(*args):pytest.fail("scope called")
    with pytest.raises(PermissionError):
        scope_authorized(select(literal(1)),{"x":scope},{"x":1},actor=1,authorize=lambda *a:False)
