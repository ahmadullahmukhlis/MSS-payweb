from unittest.mock import Mock
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model
from pyweb.query_selection import simple_page

class OffsetBudgetRow(Model):
    __tablename__="offset_budget_rows_985"
    id:Mapped[int]=mapped_column(primary_key=True)

def query():
    q=Mock()
    q.model=OffsetBudgetRow
    q.statement=select(OffsetBudgetRow).order_by(OffsetBudgetRow.id)
    return q

def test_oversized_pagination_never_executes():
    q=query()
    with pytest.raises(ValueError,match="offset exceeds"):
        simple_page(q,page=2**63+1,per_page=1)
    q._new.assert_not_called()
    q.offset.assert_not_called()

def test_valid_page_uses_bounded_fetch():
    q=query()
    stable=q._new.return_value
    stable.offset.return_value.limit.return_value.get.return_value=["a","b","c"]
    assert simple_page(q,page=2,per_page=2)=={"data":["a","b"],"page":2,"per_page":2,"has_more":True}
    stable.offset.assert_called_once_with(2)
    stable.offset.return_value.limit.assert_called_once_with(3)
    assert len(q._new.call_args.args[0]._order_by_clauses)==2
