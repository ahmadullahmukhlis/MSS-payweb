import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb import Database
from pyweb.eloquent import Eloquent,EloquentModel

class FacadeProduct(EloquentModel):
    __tablename__="eloquent_facade_products"
    __fillable__=("name",)
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]

@pytest.fixture
def db(tmp_path):
    database=Database("sqlite:///"+str(tmp_path/"facade.db"))
    FacadeProduct.__table__.create(database.engine)
    try:yield database
    finally:database.dispose()

def test_model_first_crud(db):
    with Eloquent.transaction(db):
        product=FacadeProduct.create(name="Laptop")
        key=product.id
        assert FacadeProduct.find(key) is product
        assert FacadeProduct.where("name","Laptop").first() is product
        product.name="Desktop"
        product.save()
    with Eloquent.transaction(db):
        product=FacadeProduct.find(key)
        assert product.name=="Desktop"
        assert len(FacadeProduct.all())==1
        product.delete()
    with Eloquent.transaction(db):
        assert FacadeProduct.all()==[]

def test_scope_rollback_and_cleanup(db):
    with pytest.raises(ValueError,match="abort"):
        with Eloquent.transaction(db):
            FacadeProduct.create(name="rollback")
            raise ValueError("abort")
    with pytest.raises(RuntimeError,match="Eloquent.transaction"):
        FacadeProduct.all()
    with Eloquent.transaction(db):
        assert FacadeProduct.all()==[]

def test_fillable_and_explicit_session(db):
    with db.transaction() as session:
        with pytest.raises(ValueError,match="Unfillable"):
            FacadeProduct.create(session,id=100,name="invalid")
        product=FacadeProduct.create(session,name="valid")
        assert FacadeProduct.find(session,product.id) is product
        assert FacadeProduct.find(id=product.id,session=session) is product

def test_nested_scope_uses_savepoint(db):
    with Eloquent.transaction(db) as outer:
        with Eloquent.transaction(db) as inner:
            assert inner is outer
            FacadeProduct.create(name="kept")
        with pytest.raises(RuntimeError, match="abort"):
            with Eloquent.transaction(db):
                FacadeProduct.create(name="discarded")
                raise RuntimeError("abort")
        assert [row.name for row in FacadeProduct.all()]==["kept"]
