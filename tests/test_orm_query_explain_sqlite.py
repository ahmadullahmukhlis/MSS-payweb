from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.orm_query_explain_sqlite import explain
class ExplainItem(Model):
    __tablename__="explain_items_test"
    id:Mapped[int]=mapped_column(primary_key=True)
def test_explain():
    db=Database("sqlite://")
    ExplainItem.__table__.create(db.engine)
    with db.transaction() as s:
        assert explain(ExplainItem.query(s).where("id",1))
