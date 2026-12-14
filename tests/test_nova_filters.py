import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb import Database,Model
from pyweb.nova_resources import AdminResources,Resource
from pyweb.nova_filters import filtered_page
class Row(Model):
    __tablename__="nova_filter_test"
    id:Mapped[int]=mapped_column(primary_key=True)
    owner:Mapped[int]
    title:Mapped[str]
def test_filters_preserve_scope():
    db=Database("sqlite://");Row.__table__.create(db.engine)
    registry=AdminResources(db,{"rows":Resource(Row,("title",),lambda u:Row.owner==u,lambda u,a:True)})
    try:
        with db.transaction() as s:s.add_all([Row(id=1,owner=1,title="a"),Row(id=2,owner=2,title="a"),Row(id=3,owner=1,title="b")])
        assert filtered_page(registry,1,"rows",{"title":"a"},allowed={"title":str})["data"]==[{"id":1,"fields":{"title":"a"}}]
        with pytest.raises(ValueError):filtered_page(registry,1,"rows",{"owner":2},allowed={"title":str})
        with pytest.raises(ValueError):filtered_page(registry,1,"rows",{"title":2},allowed={"title":str})
    finally:db.engine.dispose()
