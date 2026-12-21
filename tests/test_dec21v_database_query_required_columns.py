import pytest
from sqlalchemy import Integer,String
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb import database_query_required_columns as c
class ProjectionTestItem(Model):
    __tablename__="projection_test_item"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    name:Mapped[str|None]=mapped_column(String,nullable=True)
@pytest.fixture
def q():
    d=Database("sqlite://");ProjectionTestItem.__table__.create(d.engine)
    try:
        with d.transaction() as s:
            s.add(ProjectionTestItem(id=1,name=None));s.flush()
            yield ProjectionTestItem.query(s)
    finally: d.dispose()
def test_pk(q): assert c.primary_column_names(q)==("id",)
def test_nullable(q): assert c.nullable_column_names(q)==("name",)
def test_selection(q): assert c.projection_selection(q,["name"],allowed=["id","name"],required=["id"])==("id","name")
def test_statement(q): assert c.projection_statement(q.limit(0),["id"])._limit_clause.value==0
def test_rows(q): assert c.projection_rows(q,["id"])==[{"id":1}]
def test_allowed(q): assert c.projection_allowed_rows(q,["id"],allowed=["id"])==[{"id":1}]
def test_authorized(q):
    with pytest.raises(PermissionError): c.projection_authorized_rows(q,["name"],allowed=["name"],actor=1,authorize=lambda *a:False)
def test_nonnull(q):
    with pytest.raises(ValueError): c.projection_require_nonnull(q,["name"])
def test_keyed(q): assert c.projection_keyed(q,"id",["name"])=={1:{"id":1,"name":None}}
def test_transform(q): assert c.projection_transform(q,["id"],lambda v:v["id"])==[1]
