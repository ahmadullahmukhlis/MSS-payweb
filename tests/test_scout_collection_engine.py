import pytest
from contextlib import contextmanager
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, Mapped, mapped_column
from pyweb.database import Model
from pyweb.scout_collection_engine import CollectionEngine
from pyweb.scout_hydration import search_models
from pyweb.scout_import import ModelImport, wait_task


def engine(**options):
    return CollectionEngine("products",fields=["id","title","body"],searchable=["title","body"],**options)


def test_index_search_projection_and_task():
    index=engine()
    uid=index.index_documents([{"id":"1","title":"Café café"},{"id":"2","title":"CAFE\u0301","body":"coffee"}])
    assert index.task(uid)=="succeeded"
    wait_task(index,uid)
    page=index.search_page("café",limit=1,fields=["id"])
    assert page["hits"]==[{"id":"1"}] and page["estimated_total"]==2
    assert index.search("café coffee")==[{"id":"2","title":"CAFE\u0301","body":"coffee"}]
    assert index.search("café",offset=1,fields=["id"])==[{"id":"2"}]
    assert index.get_document("1",fields=["id"])=={"id":"1"}


def test_atomic_capacity_and_copy():
    index=engine(max_documents=1)
    document={"id":"1","title":"original"}
    index.index_documents([document])
    document["title"]="changed"
    with pytest.raises(ValueError):
        index.index_documents([{"id":"1","title":"replace"},{"id":"2","title":"second"}])
    assert index.get_document("1")["title"]=="original"
    assert index.statistics()["documents"]==1
    index.delete("1")
    assert index.statistics()=={"documents":0,"bytes":0}
    assert not index.search("original")


@pytest.mark.parametrize("rows",[[{"id":"1","unknown":"private"}],
    [{"id":"1","title":42}],[{"id":"1"},{"id":"1"}]])
def test_invalid_batch(rows):
    index=engine()
    with pytest.raises(ValueError):
        index.index_documents(rows)
    assert index.statistics()["documents"]==0


class Product(Model):
    __tablename__="test_collection_scout_product"
    id:Mapped[int]=mapped_column(primary_key=True)
    tenant:Mapped[int]=mapped_column()
    title:Mapped[str]=mapped_column()


class DB:
    def __init__(self):
        self.engine=create_engine("sqlite://")
        Product.__table__.create(self.engine)
    @contextmanager
    def transaction(self):
        with Session(self.engine) as s,s.begin():
            yield s


def test_authoritative_hydration_and_import():
    db=DB()
    with db.transaction() as s:
        s.add_all([Product(id=1,tenant=1,title="Tea"),Product(id=2,tenant=2,title="Tea")])
    index=engine()
    importer=ModelImport(db,index,Product,lambda tenant:Product.tenant==tenant,
                         lambda row:{"id":str(row.id),"title":row.title})
    assert importer.batch(1)["count"]==1
    index.index_documents([{"id":"2","title":"Tea"},{"id":"3","title":"Tea"}])
    hits=search_models(db,index,Product,1,"tea",scope=lambda tenant:Product.tenant==tenant,
                       project=lambda row:{"id":row.id})
    assert hits==[{"id":1}]
