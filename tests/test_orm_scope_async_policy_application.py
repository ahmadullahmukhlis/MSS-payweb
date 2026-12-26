import asyncio
import pytest
from sqlalchemy import select,literal
from pyweb.orm_query_conditional_scopes import scope_async_authorized

def test_preflight():
    calls=[]
    async def scope(statement,value):
        calls.append(value)
        return statement.where(literal(value)==1)
    async def allow(actor,key,value):return key=="a"
    registry={"a":scope,"b":scope}
    with pytest.raises(PermissionError):
        asyncio.run(scope_async_authorized(select(literal(1)),registry,{"a":1,"b":2},actor="owner",authorize=allow))
    assert not calls
    result=asyncio.run(scope_async_authorized(select(literal(1)),registry,{"a":1},actor="owner",authorize=allow))
    assert len(result._where_criteria)==1 and calls==[1]
