from pyweb.orm_composite_identity import CompositeIdentity
from sqlalchemy import select
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
class Base(DeclarativeBase): pass
class Item(Base):
    __tablename__='composite_identity_test'
    tenant:Mapped[int]=mapped_column(primary_key=True)
    id:Mapped[int]=mapped_column(primary_key=True)
class Fake:
    def get(self,model,key): return key
from pyweb.orm_composite_identity import identity_from_key, identity_matches, identity_index, identity_difference, identity_expression, identity_filter_query, identity_filter_batch, identity_for_model, identity_model_key, identity_find

def test_identity_from_key():
    i=CompositeIdentity(('tenant','id'));table=Item.__table__;cols=table.c
    assert identity_from_key(i,(1,2))=={'tenant':1,'id':2}


def test_identity_matches():
    i=CompositeIdentity(('tenant','id'));table=Item.__table__;cols=table.c
    assert identity_matches(i,{'tenant':1,'id':2},{'tenant':1,'id':2})


def test_identity_index():
    i=CompositeIdentity(('tenant','id'));table=Item.__table__;cols=table.c
    assert identity_index(i,[{'tenant':1,'id':2}])=={(1,2):{'tenant':1,'id':2}}


def test_identity_difference():
    i=CompositeIdentity(('tenant','id'));table=Item.__table__;cols=table.c
    assert identity_difference(i,[],[{'tenant':1,'id':2}])['added']==((1,2),)


def test_identity_expression():
    i=CompositeIdentity(('tenant','id'));table=Item.__table__;cols=table.c
    assert str(identity_expression(i,cols,{'tenant':1,'id':2})).count('AND')==1


def test_identity_filter_query():
    i=CompositeIdentity(('tenant','id'));table=Item.__table__;cols=table.c
    assert 'WHERE' in str(identity_filter_query(i,select(table),cols,{'tenant':1,'id':2}))


def test_identity_filter_batch():
    i=CompositeIdentity(('tenant','id'));table=Item.__table__;cols=table.c
    assert 'WHERE' in str(identity_filter_batch(i,select(table),cols,[]))


def test_identity_for_model():
    i=CompositeIdentity(('tenant','id'));table=Item.__table__;cols=table.c
    assert identity_for_model(Item).fields==('tenant','id')


def test_identity_model_key():
    i=CompositeIdentity(('tenant','id'));table=Item.__table__;cols=table.c
    assert identity_model_key(Item(tenant=1,id=2))==(1,2)


def test_identity_find():
    i=CompositeIdentity(('tenant','id'));table=Item.__table__;cols=table.c
    assert identity_find(Fake(),Item,{'tenant':1,'id':2})==(1,2)
