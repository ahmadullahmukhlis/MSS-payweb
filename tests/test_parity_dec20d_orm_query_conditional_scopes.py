import pytest
from sqlalchemy import select,literal,delete,table
from pyweb.orm_query_conditional_scopes import apply_scopes

def test_scope_contract():
    stmt=select(literal(1))
    assert apply_scopes(stmt,{"x":lambda s,v:s},{"x":1}) is stmt
    async def invalid(s,v):return s
    with pytest.raises(TypeError):apply_scopes(stmt,{"x":invalid},{"x":1})
    with pytest.raises(TypeError):apply_scopes(stmt,{"x":lambda s,v:delete(table("items"))},{"x":1})
