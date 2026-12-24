import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model,Database
from pyweb.scout_collection_engine import CollectionEngine
from pyweb.scout_hydration import search_models

class ScopedProduct(Model):
    __tablename__="scout_hydration_scoped_product"
    key:Mapped[int]=mapped_column("product_id",primary_key=True)
    owner:Mapped[int]
    visible:Mapped[bool]
    title:Mapped[str]
    __query_scopes__=(lambda model,session:model.visible.is_(True),)

def setup():
    db=Database("sqlite://")
    ScopedProduct.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([ScopedProduct(key=1,owner=1,visible=True,title="one"),
                   ScopedProduct(key=2,owner=1,visible=False,title="two"),
                   ScopedProduct(key=3,owner=2,visible=True,title="three")])
    engine=CollectionEngine("products",fields=["id","title"],searchable=["title"])
    engine.index_documents([{"id":str(i),"title":"search"} for i in (1,2,3)])
    return db,engine

def test_global_and_actor_scopes_intersect():
    db,engine=setup()
    result=search_models(db,engine,ScopedProduct,1,"search",
        scope=lambda user:ScopedProduct.owner==user,project=lambda row:row.title)
    assert result==["one"]

def test_projection_is_sync_and_uses_database_not_hit():
    db,engine=setup()
    async def project(row):return row.title
    with pytest.raises(TypeError):
        search_models(db,engine,ScopedProduct,1,"search",
            scope=lambda user:ScopedProduct.owner==user,project=project)

def test_non_sql_scope_rejected():
    db,engine=setup()
    for scope in (lambda u:"owner=1",lambda u:True,lambda u:None):
        with pytest.raises(PermissionError):
            search_models(db,engine,ScopedProduct,1,"search",scope=scope,project=lambda r:r.key)
