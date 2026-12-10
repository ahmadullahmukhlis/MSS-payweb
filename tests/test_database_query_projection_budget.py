import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model,Database
from pyweb.database_query_projection_budget import project
class ProjectionItem(Model):
    __tablename__="projection_budget_item"
    id:Mapped[int]=mapped_column(primary_key=True)
def test_projection():
    db=Database("sqlite://")
    ProjectionItem.__table__.create(db.engine)
    with db.transaction() as s:
        ProjectionItem.create(s,id=1)
        ProjectionItem.create(s,id=2)
        assert project(ProjectionItem.query(s).where("id",1),["id"])==[{"id":1}]
        with pytest.raises(ValueError):project(ProjectionItem.query(s),["id"],max_rows=1)
