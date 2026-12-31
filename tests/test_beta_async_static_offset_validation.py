import pytest
from sqlalchemy import select, literal, bindparam
from pyweb.database_async_session import _bounded_select


@pytest.mark.parametrize("offset", [-1, 2**63, bindparam("start")])
def test_bounded_select_rejects_invalid_offsets(offset):
    with pytest.raises(ValueError, match="Expected static query offset"):
        _bounded_select(select(literal(1)).offset(offset), 10)


def test_bounded_select_preserves_static_offset_and_limit():
    statement = _bounded_select(select(literal(1)).offset(3).limit(2), 10)
    assert statement._offset_clause.value == 3
    assert statement._limit_clause.value == 2
