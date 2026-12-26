import asyncio
import pytest
from sqlalchemy import table,column,select
from pyweb.orm_relationship_existence_query import relationship_async_authorized_flags

def test_async_flags():
    parent=table("parents",column("id"))
    child=table("children",column("parent"))
    spec={"has_children":(child,[child.c.parent],[parent.c.id],None)}
    async def authorize(actor,name):return actor=="owner"
    with pytest.raises(PermissionError):
        asyncio.run(relationship_async_authorized_flags(select(parent),spec,actor="guest",authorize=authorize))
    result=asyncio.run(relationship_async_authorized_flags(select(parent),spec,actor="owner",authorize=authorize))
    assert list(result.selected_columns.keys())==["id","has_children"]
