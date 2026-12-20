import pytest
from pyweb.database import Query
from pyweb.orm_query_tap import compose

def test_async_callback_rejected():
    query=object.__new__(Query)
    async def transform(q):
        return q
    async def observer(index,q):
        return None
    with pytest.raises(TypeError):
        compose(query,transform)
    with pytest.raises(TypeError):
        compose(query,lambda q:q,observe=observer)
