import pytest
from sqlalchemy.exc import InvalidRequestError
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model,Database
from pyweb.database_query_required_columns import selected_columns
class SelectedItem(Model):
    __tablename__="selected_column_item"
    id:Mapped[int]=mapped_column(primary_key=True)
    detail:Mapped[str]
def test_selected():
    db=Database("sqlite://")
    SelectedItem.__table__.create(db.engine)
    with db.transaction() as s:SelectedItem.create(s,id=1,detail="data")
    with db.transaction() as s:
        row=selected_columns(SelectedItem.query(s),["id"]).first()
        assert row.id==1
        with pytest.raises(InvalidRequestError):_ = row.detail
