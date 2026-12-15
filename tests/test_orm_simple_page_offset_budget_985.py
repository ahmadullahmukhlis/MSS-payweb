from unittest.mock import Mock
import pytest
from pyweb.query_selection import simple_page

def test_oversized_pagination_never_executes():
    q=Mock()
    q.statement._order_by_clauses=(object(),)
    q.statement._limit_clause=None
    q.statement._offset_clause=None
    with pytest.raises(ValueError,match="offset exceeds"):
        simple_page(q,page=2**63+1,per_page=1)
    q.offset.assert_not_called()

def test_valid_page_uses_bounded_fetch():
    q=Mock()
    q.statement._order_by_clauses=(object(),)
    q.statement._limit_clause=None
    q.statement._offset_clause=None
    q.offset.return_value.limit.return_value.get.return_value=["a","b","c"]
    assert simple_page(q,page=2,per_page=2)=={"data":["a","b"],"page":2,"per_page":2,"has_more":True}
    q.offset.assert_called_once_with(2)
