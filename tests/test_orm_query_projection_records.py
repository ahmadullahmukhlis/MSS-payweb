import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model,Database
from pyweb.orm_query_projection_records import project
class ProjectionItem(Model):
    __tablename__="projection_items_test"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
    secret:Mapped[str]
def test_project():
    db=Database("sqlite://")
    ProjectionItem.__table__.create(db.engine)
    with db.transaction() as s:
        ProjectionItem.create(s,name="a",secret="hidden")
        assert project(ProjectionItem.query(s),"name")==[{"name":"a"}]
        with pytest.raises(ValueError):project(ProjectionItem.query(s),"secret")
