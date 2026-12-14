import csv,io,pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb import Database,Model
from pyweb.nova_resources import AdminResources,Resource
from pyweb.nova_csv_export import export_page
class Row(Model):
    __tablename__="nova_csv_export_test"
    id:Mapped[int]=mapped_column(primary_key=True)
    owner:Mapped[int]
    title:Mapped[str]
def test_export_scope_policy_and_formula_escape():
    db=Database("sqlite://");Row.__table__.create(db.engine)
    service=AdminResources(db,{"rows":Resource(Row,("title",),lambda u:Row.owner==u,lambda u,a:u==1)})
    try:
        with db.transaction() as s:s.add_all([Row(id=1,owner=1,title="=1+1"),Row(id=2,owner=2,title="private")])
        result=export_page(service,1,"rows")
        assert list(csv.reader(io.StringIO(result["content"].decode())))==[["record_id","title"],["1","'=1+1"]]
        with pytest.raises(PermissionError):export_page(service,2,"rows")
    finally:db.engine.dispose()
