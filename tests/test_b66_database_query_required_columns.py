
import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model,Database
from pyweb.database_query_required_columns import selected_columns
class B66SelectedItem(Model):
    __tablename__="b66_selected_column_item"
    id:Mapped[int]=mapped_column(primary_key=True)
    detail:Mapped[str]
@pytest.fixture
def query():
    db=Database("sqlite://")
    with db.transaction() as s:
        yield B66SelectedItem.query(s)
@pytest.mark.parametrize("names", ["id",b"id",None,[],["id","id"],["unknown"],[[]]])
def test_invalid_projection(query,names):
    with pytest.raises(ValueError): selected_columns(query,names)
def test_projection_budget(query):
    with pytest.raises(ValueError): selected_columns(query,["id","detail"],maximum=1)
def test_boolean_budget(query):
    with pytest.raises(ValueError): selected_columns(query,["id"],maximum=True)
def test_generator_projection(query):
    assert selected_columns(query,iter(["id"]),maximum=1).model is B66SelectedItem
