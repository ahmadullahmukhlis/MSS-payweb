import asyncio
from types import SimpleNamespace
import pytest
from pyweb.orm_async_query import AsyncQuery

def test_hidden_projection_preflight():
    query=object.__new__(AsyncQuery)
    query.model=SimpleNamespace(__hidden__=("private",))
    for field in ("password_hash","digest","secret","private"):
        with pytest.raises(ValueError):asyncio.run(query.pluck(field))
        with pytest.raises(ValueError):asyncio.run(query.aggregate(field,"sum"))
        with pytest.raises(ValueError):asyncio.run(query.authorized_fields(field,actor="owner",authorize=lambda *args:pytest.fail("Hidden field authorized")))
