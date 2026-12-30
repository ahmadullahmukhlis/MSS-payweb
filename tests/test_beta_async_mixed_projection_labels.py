import asyncio
import pytest
from sqlalchemy import select,literal,table,column
from pyweb.database_async_session import _index_projection_keys,async_select_rows


def test_mixed_label_collision_is_rejected_before_session_access():
    relation=table("records",column("id"))
    ambiguous=select(relation.c.id,literal(1).label("id"))
    with pytest.raises(ValueError,match="Ambiguous projected column labels"):
        _index_projection_keys(ambiguous)
    async def run():
        with pytest.raises(ValueError,match="Ambiguous projected column labels"):
            await async_select_rows(object(),ambiguous)
    asyncio.run(run())


def test_explicit_first_label_and_ordinary_disambiguation_remain_supported():
    relation=table("records",column("id"))
    other=table("other",column("id"))
    assert _index_projection_keys(select(literal(1).label("id"),relation.c.id))=={"id","id_1"}
    assert _index_projection_keys(select(relation.c.id,other.c.id))=={"id","id_1"}
    with pytest.raises(ValueError,match="Ambiguous projected column labels"):
        _index_projection_keys(select(literal(1).label("id"),literal(2).label("id")))
