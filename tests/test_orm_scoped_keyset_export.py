from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.orm_scoped_keyset_export import export_pages
class ExportItem(Model):
    __tablename__="export_test_item"
    id:Mapped[int]=mapped_column(primary_key=True)
    group:Mapped[int]
def test_export():
    db=Database("sqlite://")
    ExportItem.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([ExportItem(id=i,group=i%2) for i in range(1,6)])
        s.flush()
        pages=export_pages(ExportItem.query(s).where("group",1),size=2)
        assert [[x.id for x in page] for page in pages]==[[1,3],[5]]
